# Test hook: runs the daily fashion reel in preview mode (posts nothing).
import os, runpy, sys
os.environ['DRY'] = 'yes'
runpy.run_path(os.path.join(os.path.dirname(__file__), '..', 'fashion', 'run.py'), run_name='__main__')
try: print(open('out/caption.txt').read())
except Exception: pass
