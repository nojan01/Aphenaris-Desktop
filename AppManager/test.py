import os, subprocess, time, signal
from dataclasses import replace
from processes import *
p=ProcessInfo(21,1,'demo',1,'S','/user.slice/app.slice/app-demo-23.scope',1,1,1)
child=replace(p,pid=22,ppid=21)
other=replace(p,pid=23,cgroup='/user.slice/app.slice/background.service')
groups=group_apps({i.pid:i for i in [p,child,other,replace(p,pid=24)]},[(21,'demo.desktop','Demo',True)])
assert len(groups)==1 and groups[0].hung and termination_order(groups[0].processes)==[22,21]
assert group_apps({21:p},[])==[]
for force in (False,True):
    with subprocess.Popen(['/usr/bin/sleep','12']) as demo:
        time.sleep(.05)
        target=read_process(demo.pid,time.clock_gettime(time.CLOCK_BOOTTIME))
        assert target and target.pid==demo.pid and target.command=='sleep'
        try:
            deliver([replace(target,start=target.start-1)],force)
            raise AssertionError('stale PID accepted')
        except RuntimeError: pass
        assert demo.poll() is None
        deliver([target],force)
        assert demo.wait(timeout=2)==-(signal.SIGKILL if force else signal.SIGTERM)
print('Test OK: group, PID reuse, TERM, KILL')
