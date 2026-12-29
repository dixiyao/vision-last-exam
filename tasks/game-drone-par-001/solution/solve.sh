#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "${VLE_WORKSPACE_DIR:-/workspace}"
"${VLE_PYTHON:-python3}" "$here/recover.py"
