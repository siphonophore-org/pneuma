import sys

from resources.lib import actions

actions.run(dict(arg.split("=", 1) for arg in sys.argv[1:] if "=" in arg))
