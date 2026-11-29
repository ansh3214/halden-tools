import sys
for f in ('loco_lib.py','wheels.py','preview.py'):
    exec(open(r'D:\Unreal engine\Game\tools\loco\%s' % f, encoding='utf8').read())
wheelset(RD, 14, True, CRANK, True, 'DriveWheelset', 0.6, 0.6 + math.pi / 2)
part('MainRod')
rod(2.25, 0.145, 0.095, 0.052, name='MainRod')
place('DriveWheelset', (0, 0, RD), 0, '')
place('MainRod', (0.0 + CRANK * math.cos(0.6), Y_W + 0.30, RD + CRANK * math.sin(0.6)), 0, '')
print('FACES', stats())
build_scene(None)
setup_world()
shot(r'D:\Unreal engine\Game\production\qa\evidence\loco-t1-wheel-side.png', (0, 4.2, RD), (0, 0, RD), 85)
shot(r'D:\Unreal engine\Game\production\qa\evidence\loco-t1-wheel-3q.png', (2.6, 2.6, 1.6), (0, 0.6, RD - 0.1), 50)
