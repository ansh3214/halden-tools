for f in ('loco_lib.py','wheels.py','body.py','preview.py'):
    exec(open(r'D:\Unreal engine\Game\tools\loco\%s' % f, encoding='utf8').read())
frames(); running_plate(); boiler(); smokebox(); chimney(); dome_and_valves(); cab()
place('Loco_Body', (0, 0, 0), 0, '')
print('FACES', stats())
build_scene(None)
setup_world()
shot(r'D:\Unreal engine\Game\production\qa\evidence\loco-t2-body-3q.png', (21.0, -9.5, 3.6), (12.8, 0, 2.0), 40)
