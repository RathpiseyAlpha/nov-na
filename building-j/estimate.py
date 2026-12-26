# ITC booklet p6, with the campus aerial fit and roof displacement from the campus survey.
import math
from math import sin,cos
c=[-256.12334,-136.37111,89.00295,.65444916,-.32043624,.0023636,1056.70568,635.87250,478.43879,.00802876]
def proj(X,Y,Z,c=c):
 x,y,z,yaw,pitch,r,f,cx,cy,k=c
 d=(X-x)*cos(yaw)+(Y-y)*sin(yaw)
 h=(X-x)*sin(yaw)-(Y-y)*cos(yaw)
 t=d*cos(pitch)+(Z-z)*sin(pitch)
 a,b=h/t,(d*sin(pitch)-(Z-z)*cos(pitch))/t
 L=f*(1+k*(a*a+b*b))
 return (round(cx+(a*cos(r)-b*sin(r))*L,2),round(cy+(b*cos(r)+a*sin(r))*L,2))

# Readings on page 6 at native resolution, scaled to the camera calibration.
def pixel(u,v):
 return u*1280/3368,v*959/2524
def solve(u,v,plane):
 def error(z):
  (a,b),(p,q)=plane(z)
  return abs(b+(u-a)*(q-b)/(p-a)-v)
 return min((i/100 for i in range(500,3600)),key=error)
def roof(z):
 return [proj(x+.327*z,y-.207*z,z) for x,y in [(-118.3,72.45),(-68.4,72.8)]]
for point in [(891,1026),(1278,936)]:
 print("Eave",solve(*pixel(*point),roof))
for x,rows in [(995,[1060,1101,1141,1181]),(1220,[1003,1039,1076,1113,1149])]:
 levels=[solve(*pixel(x,y),lambda z:[proj(X,65,z) for X in (-108,-58)]) for y in rows]
 print(levels,(levels[0]-levels[-1])/(len(rows)-1))

print("Crest",solve(*pixel(823,992),lambda z:[proj(x+.327*z,79.3-.207*z,z) for x in (-118.8,-68.4)]))
