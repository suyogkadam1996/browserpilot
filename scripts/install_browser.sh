#!/usr/bin/env bash
# Install the browser that the robot drives, and the Linux packages it needs.
#
#     bash scripts/install_browser.sh
set -euo pipefail

# The cloud computer's image lists a package source for Yarn, which we don't use. If its
# signature has expired, it stops every package installation, so we take it off the list.
sudo rm -f /etc/apt/sources.list.d/yarn.list

python -m playwright install --with-deps chromium
echo "The browser is installed."
