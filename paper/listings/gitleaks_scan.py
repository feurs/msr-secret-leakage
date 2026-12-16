# The runner builds the argument list before executing it.
command = [str(BINARY), "git", str(repo), "--config", str(CONFIG)]
command.extend(history_options)
command.extend(report_options)
with log.open("wb") as handle:
    result = subprocess.run(
        command, stdout=handle, stderr=handle, env=ENV, timeout=660
    )
if result.returncode not in (0, 10):
    raise RuntimeError("Gitleaks execution failed")
