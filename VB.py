#!/usr/bin/env python3
import sys
if len(sys.argv)>1 and sys.argv[1]=="setup":
    from setup import install; install()
elif len(sys.argv)>1:
    from voicebridge_cli import main; main()
else:
    from voicebridge_gui import main; main()
