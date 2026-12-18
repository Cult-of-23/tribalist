"""Read the JUCE-rendered frames and verify the default Tribalist surface, no editing."""
from pathlib import Path
import sys
from PIL import Image
root=Path(sys.argv[1])
problems=[]
def check(ok,what):
    print("PASS" if ok else "FAIL",what)
    if not ok: problems.append(what)
for name,scale in (('Devices.png',1),('Devices-150.png',1.5)):
    im=Image.open(root/name)
    check(im.size==(int(1120*scale),int(842*scale)),f'{name} full Tribalist geometry {im.size}')
    colors={}
    for y in range(int(104*scale)):
        for x in range(im.width):
            px=im.getpixel((x,y))[:3]
            colors[px]=colors.get(px,0)+1
    check(sum(n for (r,g,b),n in colors.items() if r>225 and b>65 and g<145)>120*scale*scale,
          f'{name} sunset and orchids')
    check(sum(n for (r,g,b),n in colors.items() if r<80 and g>138 and b>94)>130*scale*scale,
          f'{name} tropical foliage')
    def at(x,y):return im.getpixel((int(x*scale),int(y*scale)))[:3]
    for j,index in enumerate([2,10,0,6]):
        x=305+48*index+6*(index//4)
        y=556+37*j+104
        light=at(x+6,y+7)
        check(max(light)>198 and max(light)-min(light)>75,f'{name} lit stream {j+1} {light}')
        check(max(at(174,y+6))<125,f'{name} mute {j+1}')
        check(max(at(1060,y+6))<150,f'{name} no spill at right edge')
    check(max(at(731,104+25))<125,f'{name} lead mute ready')
sys.exit(bool(problems))

