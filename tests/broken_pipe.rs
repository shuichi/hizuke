//! Close the read end before spawning to make the first attempted write fail
//! deterministically, even when the entire plan would fit in a pipe buffer.
use std::fs;
use std::io;
use std::path::Path;
use std::process::{Command, Stdio};

use tempfile::TempDir;

fn closed_pipe() -> Stdio {
    let (reader, writer) = io::pipe().unwrap();
    drop(reader);
    writer.into()
}

fn command(root: &Path, args: &[&str]) -> Command {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_hizuke"));
    cmd.current_dir(root).args(args).stdin(Stdio::null());
    cmd
}

#[test]
fn broken_stderr_fails_before_apply_undo_and_recovery() {
    let dir = TempDir::new().unwrap();
    let root = dir.path();
    let original = root.join("camera.jpg");
    fs::write(&original, b"photo").unwrap();
    let expect_failure = |action: &str| {
        let result = command(root, &[action, "--yes"])
            .stderr(closed_pipe())
            .output()
            .unwrap();
        assert_eq!(result.status.code(), Some(1), "{action}: {result:?}");
        assert!(result.stdout.is_empty());
    };

    expect_failure("apply");
    assert_eq!(fs::read(&original).unwrap(), b"photo");
    assert!(!root.join(".hizuke").exists());

    let applied = command(root, &["apply", "--yes"]).output().unwrap();
    assert!(applied.status.success(), "{applied:?}");
    expect_failure("undo");
    assert!(!original.exists());
    assert_eq!(
        hizuke::engine::history(root).unwrap()[0].status,
        "committed"
    );

    // Simulate a crash before publication of the first journal record.
    let unfinished = root.join(".hizuke/transactions/unfinished");
    fs::create_dir(&unfinished).unwrap();
    expect_failure("recover");
    assert!(fs::read_dir(unfinished).unwrap().next().is_none());
}

#[test]
fn broken_stdout_is_harmless_for_results() {
    let dir = TempDir::new().unwrap();
    let root = dir.path();
    let original = root.join("camera.jpg");
    fs::write(&original, b"photo").unwrap();
    for args in [
        &["preview"][..],
        &["preview", "--json"],
        &["history"],
        &["apply", "--yes", "--json"],
    ] {
        let result = command(root, args).stdout(closed_pipe()).output().unwrap();
        assert!(result.status.success(), "{args:?}: {result:?}");
        assert!(result.stderr.is_empty());
    }
    assert!(!original.exists());
    assert_eq!(
        hizuke::engine::history(root).unwrap()[0].status,
        "committed"
    );
}
