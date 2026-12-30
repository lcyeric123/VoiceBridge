#!/usr/bin/env python3
"""VoiceBridge executable entry: GUI default, CLI with args."""
import sys
if len(sys.argv)>1:
    from voicebridge_cli import main
    main()
else:
    from voicebridge_gui import main
    main()
