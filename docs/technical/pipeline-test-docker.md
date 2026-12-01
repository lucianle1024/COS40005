# Run the Evidence Pipeline and Tests with Docker

This guide covers running the case pipeline and backend tests from Windows or Linux using Docker. Commands assume the repository root is the current directory.

## Prerequisites

- Docker Desktop on Windows, or Docker Engine on Linux, installed and running.
- Python 3.10 or later on the host for the cross-platform pipeline runner.
- The repository checkout, including the complete Zircolite release directory at `data/pipeline/Zircolite-4.9.0-linux-x64/`.
- Each case's source ZIP under `data/scenarios/<case_id>/`, such as `case_01/empire_launcher_vbs.zip`.

The pipeline Docker image installs DuckDB and 7-Zip, and includes Zircolite. It uses Zircolite's bundled Windows ruleset; a separate Sigma checkout and a host Python virtual environment are not needed for the Docker workflow. Keep the entire Zircolite release directory together because its executable depends on bundled files.

Check Docker is available before starting:

```text
docker info
```

On Linux, if this reports permission denied for `/var/run/docker.sock`, either configure Docker access for your account and start a new login session, or use the site's approved rootless Docker setup. Do not run the Python wrapper with `sudo`: it passes the current user's UID/GID into the container so output files remain user-owned. Membership in the `docker` group grants root-equivalent control of the host.

## Run a Case

From the repository root, run the Python wrapper. It builds or refreshes the pipeline image, mounts `data/scenarios` read-write, and runs the requested case:

### Windows PowerShell

```powershell
py -3 data/pipeline/run_case_docker.py case_01
```

Use `case_02` to run the second case. If the Python launcher is unavailable but `python` is installed, use `python` in place of `py -3`.

To override the archive password for this run:

```powershell
$env:EVIDENCE_ARCHIVE_PASSWORD = "your-password"
py -3 data/pipeline/run_case_docker.py case_01
Remove-Item Env:EVIDENCE_ARCHIVE_PASSWORD
```

### Linux

```bash
python3 data/pipeline/run_case_docker.py case_01
```

To override the archive password for this run:

```bash
EVIDENCE_ARCHIVE_PASSWORD='your-password' python3 data/pipeline/run_case_docker.py case_01
```

The pipeline runs Zircolite detection, DuckDB evidence selection, then creates and tests a 7-Zip AES-encrypted archive. Its default password is `infected`; this is a weak, conventional sample-sharing password, not suitable for sensitive material. Set a stronger password as shown above when needed.

On success, outputs are written under `data/scenarios/<case_id>/`:

- `<case_id>_data.7z`: encrypted archive containing `<case_id>_evidence.json` and `sigma_detections.json`.
- `<case_id>_data.7z.sha256`: SHA-256 checksum of the archive; this is an integrity checksum, not encryption.

The script removes the two plaintext JSON output files after successfully creating the archive. The original source ZIP remains. The extracted raw NDJSON is held in a temporary directory and removed when the pipeline exits.

## Run the Backend Test Suite

The backend tests use a separate Docker Compose image. They expect the case archive to exist, so run the case pipeline first. From the repository root:

### Windows PowerShell

```powershell
py -3 src/backend/run_docker_test.py --case case_01 --build
```

### Linux

```bash
python3 src/backend/run_docker_test.py --case case_01 --build
```

`--build` rebuilds the backend test image so it includes the current tests. Omit it on later runs if the backend image has not changed. A successful pytest summary has zero failures; some tests can be skipped when optional case data or prerequisites are unavailable. The test runner exits nonzero if Docker Compose or pytest fails.

## Troubleshooting

- **Docker unavailable or daemon not running:** start Docker Desktop or the Docker Engine, then confirm `docker info` succeeds in the same terminal used to launch the wrapper.
- **Case directory or input ZIP missing:** check the case ID and ensure a source `.zip` exists directly inside `data/scenarios/<case_id>/`.
- **Zircolite executable not found during image build/run:** restore the complete `data/pipeline/Zircolite-4.9.0-linux-x64/` release directory. The supplied image expects its Linux x64 build. On ARM hosts, Docker may need x64 emulation; a matching ARM64 Zircolite binary and Dockerfile update are preferable.
- **Permission denied writing outputs on Linux:** run the wrapper as your normal user, not with `sudo`, and ensure your user can write to `data/scenarios/<case_id>/`.
- **Archive password error in backend tests:** set `EVIDENCE_PW` to the password used to create the archive. The pipeline runner reads `EVIDENCE_ARCHIVE_PASSWORD`; the backend Compose setup reads `EVIDENCE_PW`.
- **Tests pass with skips:** inspect pytest's skip reasons before treating skipped coverage as verified.

## Checksum Note

The packaging script writes `<case_id>_data.7z.sha256`. The backend decrypt script currently looks for `<case_id>_evidence.sha256`, so it will not find that checksum under the current naming convention. Archive extraction can still succeed, but the backend test container does not verify the generated archive checksum unless those filenames are made consistent.