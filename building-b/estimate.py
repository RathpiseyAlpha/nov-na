"""Back-project two readings in the 712 x 949 lane image. Run with Python 3."""
from math import cos, sin
from itertools import product

# Local Building I survey, I_man entries of cams_new.json and cam_i.json.
# Position, yaw/pitch/roll in radians, focal length, principal point, radial term.
CAMERAS = [
    (-36.38488,59.87307,1.53801,.2428105,.1309393,-.0100377,852.4004,355.6518,474.6127,-.0017636),
    (-36.84843,59.66153,1.55389,.2488486,.1250183,-.0024852,859.7424,355.9199,480.7078,.0193144),
]


def ray(camera,u,v):
    _,_,_,a,b,r,f,cx,cy,k=camera
    i,j=(u-cx)/f,(v-cy)/f
    scale=1
    for _ in range(5):
        scale=1+k*(i*i+j*j)/scale**2
    right=(i*cos(r)+j*sin(r))/scale
    down=(-i*sin(r)+j*cos(r))/scale
    forward=cos(b)+down*sin(b)
    return (forward*cos(a)+right*sin(a),forward*sin(a)-right*cos(a),sin(b)-down*cos(b))


def estimate(camera,edge_y=501,east_x=67.8):
    x,y,z=camera[:3]
    dx,dy,dz=ray(camera,594,edge_y)
    distance=(east_x-x)/dx
    # Check the foreground subject on level ground at the foot's projected depth.
    feet=ray(camera,175,883)
    head=ray(camera,170,559)
    stature=z+head[2]*(-z/feet[2])*feet[0]/head[0]
    return z+distance*dz, y+distance*dy, stature


if __name__=='__main__':
    for cam in CAMERAS:
        roof,north,person=estimate(cam)
        print(f'Roof edge {roof:.2f} m, y {north:.2f} m, standing person {person:.2f} m')
    values=[estimate(cam,v,x)[0] for cam,v,x in product(CAMERAS,(496,506),(62.8,72.8))]
    print(f'Sensitivity to ±5 pixels and ±5 m in depth: {min(values):.1f}–{max(values):.1f} m')
