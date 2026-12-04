#!/usr/bin/env bash
# Download the official SDU source documents used to write data/docs/*.md
set -euo pipefail
cd "$(dirname "$0")/../data/raw"
fetch() { curl -sSL --max-time 120 "https://drive.google.com/uc?export=download&id=$2" -o "$1.pdf" && echo "$1.pdf"; }
fetch handbook-2026-2027             1nccONSadt3FNjqQUDhlxCxi5cHsy2UC5
fetch ssc-content                    1-NRUC9or7Za3ru9UXdNQHEqBWhPwB00D
fetch transcript-curriculum-calendar 16PSvQiqyc2DQziMOerR4z0eyZV44aoyh
fetch advisors-seminar               1U-nfUohnmlh050g7JoCDF6I5mVLPIG8E
fetch sdu-constitution               1Bfbz55dSgpqmiEQGEnTg08LXg7zZYmwc
fetch emergency-rules                1pH6zFGAoWMdayKQimwgPqkWW8dOjNkuo
fetch library-use-policy             1iUqJgfxKX7ZGxa86XObIINFdlq8E0R55
