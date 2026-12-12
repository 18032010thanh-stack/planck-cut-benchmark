"""The gauge, the drop, and the broadcast. Coordinates inside each cut are 800x450."""
from ink import *
import math,random
from math import sin,cos,pi
def sat(t):return max(0,min(1,t))
def u(f,a,b):
    t=sat((f-a)/(b-a));return t*t*(3-2*t)
def cam(z=1,x=400,y=225,dx=0,dy=0):
    return transform(dx+x*(1-z),dy+y*(1-z),z)
def scratches(x0,y0,x1,y1,n,seed=7):
    rng=random.Random(seed);r=rng.uniform
    for j in range(n):
        t=r(0,1);x=x0+(x1-x0)*t+r(-4,4);y=y0+(y1-y0)*t+r(-4,4);a=r(.5,5)
        poly([(x-a,y),(x+a,y-a*.65),(x+a*.5,y+a*.4),(x,y+a*.32)],rng.choice(['f3d6b338','dfd7c329','1d122f63','67596488']))
def rays(x,y,f,n,r1,r2,c,w=4,stretch=.7):
    g=random.Random(f//2+100)
    for i in range(n):
        a=2*pi*(i+g.random())/n; d=g.uniform(.65,1.2)*r1; e=g.uniform(.67,1.25)*r2
        X,Y=cos(a),sin(a)*stretch; h=g.uniform(.1,1)*w
        poly([(x+d*X,y+d*Y),(x+e*X-h*Y,y+e*Y+h*X),(x+e*X+h*Y,y+e*Y-h*X)],c)
def stripes(x,y,w,h):
    with clip([(x,y),(x+w,y),(x+w,y+h),(x,y+h)]):
        rect(x,y,w,h,'16132c')
        for j in range(int((w+h)/(h*.91))+1):
            a=x+j*h*.91
            poly([(a,y),(a+.42*h,y),(a-.42*h,y+h),(a-.84*h,y+h)],'684817')
        scratches(x,y+h*.55,x+w,y+h*.55,int(w/4))
def gauge(f):
    with cam(1+.065*u(f,1034,1050),dx=4*sin(5*f)*sat(1-abs(f-1038)/3)):
        rect(-10,-15,830,490,linear(0,0,0,450,'171427','2d2737','17162b'))
        with transform(0,85,angle=-5.5):
            for x in range(-180,850,190):
                rect(x,0,184,345,'18162b39','100e213e',3)
                for y in [10,326]:
                    circle(x+12,y,6,'1e1a30','161329',1.4)
            stripes(-50,8,267,74);stripes(620,-6,300,85)
            line([(0,172),(840,185)],'101021',5)
            line([(0,173),(840,186)],'81768866',2)
            scratches(0,173,840,186,260)
            scratches(0,158,840,171,105)
        poly([(221,39),(612,-8),(631,444),(203,449)],'17152993','0d0f1f77',5)
        for x in [225,601]:
            for y in [63,417]:circle(x,y,9,'14132755','10102188',2)
        glow(426,230,234,'ffcb72',.17)
        ellipse(405,228,187,190,linear(295,70,510,396,'f3bb50','d7982f','965720'),'261932',2.5)
        for a in [0.86,.96,1.78,3.4,4.58,4.8,5.56,5.68]:
            with transform(405+169*cos(a),228+171*sin(a),angle=a*180/pi):
                ellipse(0,0,4,8+4*sin(4*a),'ffe59a66' if a<4 or a>5 else 'ad662e88')
        ellipse(404,227,155,157,radial(355,155,280,'fff8ee','e8dedb','cac1cd'),'593435',4.5)
        ellipse(404,227,153,155,None,'30213e',1.7)
        ink='231934'
        with transform(404,227):
            for a in [136,177,200,218,230,239,247,255,262,270,311,334,351,4,13,21,28,35,40,46]:
                with transform(angle=a):
                    line([(123 if a in (136,270,46) else 136,0),(150,0)],ink,2.9 if a in (136,270,46) else 1.25)
            line([(128*cos(a*.01),128*sin(a*.01)) for a in range(7,83,2)],'757fb3',5)
        circle(483,330,4,'ecac3c',ink)
        with transform(486,273,.73,1):
            text(0,0,'100',47,ink)
            for x in [-31,1,33]:line([(x,-35),(x,-1)],'e8dedb',1.8)
        text(398,328,'G',28,'514262')
        if f in [1037,1038]:
            a=201 if f==1037 else 405
            poly([(400,225)]+[(400+145*cos(q*pi/180),225+145*sin(q*pi/180)) for q in range(133 if f==1037 else 201,a,8)],'37254c24','ffffff66',2)
        a=135 if f<1037 else 201 if f==1037 else 46.2+2.4*sin((f-1038)*2)*sat((1045-f)/7)
        with transform(400,225,angle=a):
            poly([(-29,-2),(149,5),(-29,8)],'21193228')
            poly([(-30,-4.6),(146,-1),(146,1),(-30,4.6)],linear(0,-5,0,4,'171328','3c395c','19132d'),ink,.9)
        circle(400,225,19.4,radial(395,218,30,'fff092','eba737','9b562b'),ink,1.9)
        circle(400,225,4.5,'b47730',ink,.9)
        z=350+(f-1038)*53
        rect(0,0,800,450,linear(z-71,196,z+76,265,'ffffff00','ffffff36','ffffff00'))
        if 1038<=f<1047:
            rays(400,225,1038,55,242,568,alpha('ffffff',.36*(1047-f)/9),6,.85)
            for i in range(11):
                d=f-1038
                circle(491+d*14*cos(i*2),323+d*14*sin(i*2)+d*d,2,'ebbc57bb')
        rect(0,0,800,450,alpha('d49351',.39*(1-u(f,1034,1038))))
def leak(f):
    t=f-1054 if f<1100 else f-1110
    z=(1+u(t,0,13)*.066) if f<1100 else (1.12+.065*u(t,0,9))
    r=random.Random(142);rr=r.uniform
    with cam(z):
        rect(-10,-20,820,490,radial(405,220,510,'604642','4b3339','251932'))
        for j in range(54):
            x=rr(0,800); y=rr(0,440)
            a=rr(6,110)
            poly([(x-a,y+9),(x,y-4),(x+a*.4,y-7),(x+a,y),(x+a*.42,y+12)],r.choice(['95464115','d18a6120','1a142922','b58b8420']))
        for j in range(35):
            x=rr(0,840);y=rr(0,450);a=rr(3,19)
            ellipse(x,y,a,a*.41,linear(x,y-a*.41,x,y+a*.41,'2b172678','b77d6830','f7c5a32a'))
        for p1,p2 in [((-2,102),(682,-18)),((392,31),(733,466))]:
            line([p1,p2],'b1917e49',12)
            line([p1,p2],'2e192a',8)
            for j in range(25):
                s=rr(0,1);x=p1[0]+(p2[0]-p1[0])*s+rr(-18,18); y=p1[1]+(p2[1]-p1[1])*s+rr(-18,18)
                with transform(x,y,rr(.32,1.32),rr(.31,1.2),rr(-35,41)):
                    poly([(-30,2),(-15,-2),(-9,-10),(0,-6),(6,-8),(11,-5),(26,-10),(21,2),(12,3),(9,8),(1,4),(-14,11)],r.choice(['995740','c07b54','a66c5a','693335']),'321b2b77',4)
        for j in range(17):
            x=rr(-120,800);y=rr(0,450)
            poly([(x,y),(x+rr(50,225),y-rr(8,44)),(x+12,y+1)],r.choice(['e1d7c740','2410237a']))
        cyl='2b193a'
        rect(355,-30,109,112,linear(352,12,466,12,'4a3039','674745','472f3a'),cyl,1.5)
        ellipse(409,83,54,25,'51343d',cyl,1.3)
        path('M374 87 C373 66 446 66 444 87 L423 204 Q409 217 395 204 Z','553842',cyl,2)
        ellipse(409,202,14,6,'201932',cyl)
        if f<1100:
            a=9+7*u(t,0,7);b=a
        else:
            a=[15,15,15,14,7,7,6,6,6,6][t];b=a+([0,0,2,7,0,0,0,0,0,0][t])
            if t==3:poly([(395,198),(409,178),(423,198),(420,224),(396,224)],'f6e3d87e')
        ellipse(409,203+b*.56,a+1,b+3,'9895a1bf','443545')
        ellipse(408,205+b*.58,a,b,linear(409,190,409,230,'d1b895','edc9a0','ffe4c2'),'5c4d54')
        ellipse(405,206+b*.8,a*.24,b*.16,'fff8ed')
        path(f'M{410-a*.53} {207-b*.16} Q415 {204-b*.52} {409+a*.95} {207+b*.27}',None,'fff7de',1.6)
        if f>=1110:glow(250,110,67,'fff7d8',.22)
        s=1-u(t,0,5) if f<1100 else 1-u(t,0,4)
        if f<1100:s+=u(t,13,16)
        glow(394,230,610,'ecb36a',.13+.3*s)
        rect(0,0,800,450,alpha('e5c9ac',.12*s))

def lantern(f):
    r=random.Random(83);rr=r.uniform
    with cam(1+u(f,1070,1093)*.045):
        rect(-10,-10,820,480,linear(164,21,704,379,'0c1326','1b2c4b','4f4f66'))
        path('M15 300 L118 203 L184 179 L220 179 L220 273 Q219 299 265 294 L385 290 L390 222 L476 226 L521 94 L542 91 L543 267 L578 300 Q588 330 552 331 L477 330 L596 450 L13 450 Z','16172eae','091123',5)
        poly([(0,173),(239,9),(799,376),(799,450),(602,450),(320,238)],'ffffff17')
        for x in range(42,811,22):
            a=(x-400)*.027
            line([(x+a,-10),(x,460)],'14162d',6)
            line([(x+a+2,-10),(x+2,460)],'323449',1.4)
        for j in range(16):
            y=j*31
            line([(30,y+27),(810,y-15)],'19192e',6);line([(30,y+24),(810,y-18)],'39364a',1)
        rect(0,0,800,450,linear(65,45,496,52,'121831cb','12183185','12183100'))
        for x in [30,683]:
            rect(x,0,41,460,linear(x,0,x+36,0,'20243e','0c1121'))
        glow(55,400,66,'edba77',.37);glow(745,406,100,'d9b15c',.35)
        for j in range(14):
            for i in range(4):
                rect(i*14-7,j*36+2,13,35,r.choice(['121b2b','111a2a','182330','182330','182330','c3a374']),'1d243c')
        poly([(658,239),(727,353),(730,450),(744,450),(743,348),(786,235),(732,327)],'151325')
        for x,y,a in [(732,206,45),(663,261,47),(702,228,54),(759,265,73),(806,216,38)]:
            circle(x,y,a,'272433','13162e',3)
            for j in range(39):
                q=rr(0,2*pi);d=rr(0,a);xx=x+cos(q)*d;yy=y+d*sin(q)
                c=r.choice(['27363b','303445','404539','263b3d','304348']) if yy<y else r.choice(['443933','36313a','282634'])
                points=[(xx+rr(.17,.36)*a*cos(k*.62),yy+rr(.12,.31)*a*sin(k*.62)) for k in range(10)]
                poly(points,c,'151a2cbe',.75)
                line(points[5:9],'abab7f44',1)
        ellipse(626,259,8,6,'e2dcacbb')
        ink='20182a'
        poly([(309,165),(368,171),(345,460),(287,457)],linear(293,311,360,317,'322632','523d36','362931','a67b4f'),ink,2)
        line([(329,179),(305,462)],ink)
        poly([(197,-54),(524,-35),(492,186),(410,202),(159,176)],'463332',ink,3)
        poly([(394,-10),(409,-10),(393,163),(297,153),(307,-22)],'d09a5d',ink,2)
        poly([(210,-31),(291,-24),(280,152),(189,144)],'d29a5b',ink,2)
        poly([(419,-3),(453,10),(437,159),(406,161)],'e6b572',ink,2)
        poly([(459,13),(482,17),(465,154),(444,157)],'d4a360',ink,2)
        poly([(159,152),(407,179),(491,171),(491,187),(407,200),(159,177)],'533b31',ink,2)
        poly([(405,180),(491,171),(491,187),(405,199)],'8c6742',ink,1.4)
        glow(330,6,215,'ffe198',.22)
        poly([(398,199),(416,199),(488,449),(344,456)],linear(414,196,414,448,'ffdea439','f1ba9a00'))
        glow(409,213,37,'ffe9c2',.45)
        circle(409,207,9,'dfbe99','534046')
        ellipse(406,208,2.8,1.5,'fffcef')
        t=f-1070
        if t==10:line([(400,209),(420,209)],'fffddc',2)
        if t>=11:
            with transform(421-(t-11)*5.4,333+(t-11)**2*1.5,angle=24):
                ellipse(0,0,16,10,'1d1727a2')
            with transform(267-25*(t-11),30-8*(t-11),1,.19,angle=8):
                glow(0,0,473,'e3eaff',.58*sat(1-(t-11)/4))

def nursery(f,flash):
    # Cartoon panel suspended by two steel cables.
    rim='281b32'
    for x in [491,703]:rect(x,-12,8,145,'1d192e',rim,1)
    poly([(455,108),(742,82),(744,283),(451,295)],'21182c',rim,3)
    poly([(459,113),(737,88),(742,278),(457,289)],'2f2130',rim,1)
    for x,y in [(464,119),(727,95),(463,282),(734,270)]:circle(x,y,3,'191526')
    with clip([(473,121),(722,99),(727,262),(468,273)]):
        rect(450,92,290,190,linear(520,99,525,273,*(['2e2643','c2b391','e4d9c3'] if flash else ['054667','16a4d2','8dc7e2','379fce'])))
        path('M456 238 Q505 205 599 223 Q686 205 734 218 L736 285 L451 283 Z',linear(613,218,615,272,*(['27213e','25223e'] if flash else ['1da122','086122'])))
        ellipse(606,226,25,4,'20202966')
        for x,y,a,c in [(549,155,12,'e2ede0'),(658,136,17,'cfddda')]:
            for j in [-1,1,0]:
                circle(x+j*a*.88,y+abs(j)*.26*a,a*(1-.25*abs(j)),c if not flash else 'cdbf9e')
        sun='caaa21' if not flash else 'c1afa1'
        circle(509,149,19,sun)
        for j in range(12):
            x=cos(j*pi/6);y=sin(j*pi/6);line([(509+23*x,149+23*y),(509+31*x,149+31*y)],sun,2.8)
        for x in [503,515]:circle(x,146,2,'272011')
        path('M502 153 Q508 163 516 153',None,'432615',1.9)
        with transform(609+4*sin(f*.2),205-5*abs(sin(f*.29))):
            ellipse(0,0,24,20,'efa015' if not flash else '685c4e')
            for x in [-8,8]:
                ellipse(x,-3,5,6,'f3eddc');circle(x+1,-2,2.5,'332642')
                line([(x*3.8,-31),(x*4.2,-39)],'fffbdc',2)
            path('M-7 6 L7 6 Q2 16 -7 6 Z','492321')
        poly([(467,143),(617,271),(609,271),(461,145)],'ffffff47')
        poly([(467,149),(593,271),(560,272),(469,197)],'ffffff38')
def chamber(f):
    t=f-1120;flash=t in (7,8)
    dx=-(46*u(t,0,7)+62*u(t,8,19)); dy=15*u(t,0,19)
    with transform(dx,dy,2/3):
        r=random.Random(269);rr=r.uniform
        k='211429';h='5c4a58'
        rect(-10,-60,1360,770,linear(480,-58,469,490,'16152f','2f263d','39354f'))
        poly([(-90,-35),(233,-35),(206,529),(-90,553)],'473346',k,2)
        poly([(1071,-58),(1350,-61),(1350,600),(1097,534)],'201a32',k,2)
        for x in [102,182,227,312,440,581,726,881,975,1016,1060,1130,1190,1280]:
            x1=x+(x-585)*.071
            line([(x,-30),(x1,533)],k,3)
            line([(x+2,-30),(x1+2,533)],'a18d822e',2)
            scratches(x,-30,x1,522,123,x)
        for p in [[(-20,119),(220,217),(1068,164),(1310,0)],[(-10,340),(215,366),(1090,346),(1350,216)],[(0,-85),(228,85),(1061,-10)]]:
            line(p,k,3)
            for a,b in zip(p,p[1:]):scratches(*a,*b,int((b[0]-a[0])*.43))
        for i in range(170):
            x=rr(-5,1080);y=r.choice([213-x*.05,367-.02*x,69.5-x*.1])
            rect(x,y,rr(1,6),rr(3,82),linear(x,y,x,y+64,'99350d53','a4461900'))
        for j in range(770):
            x=rr(0,1315);y=rr(-18,526);s=rr(.7,14)
            poly([(x-s,y),(x-.3*s,y-.1*s),(x+s*.66,y-1.2*s),(x+s,y+.6*s),(x+.13*s,y+.48*s),(x-s*.24,y+.98*s)],r.choice(['796a621e','170b2729','b09f7210','a4757f13']))
        for x in [330,899,1050,1134]:
            a=x+18 if x>500 else x-18
            line([(x,-50),(a,530)],k,21);line([(x,-50),(a,530)],'352a40',16)
            for j in [85,217,354,515]:
                b=x+(a-x)*(j+50)/580
                rect(b-10,j-4,20,8,'42334b',k)
                circle(b-6,j,1.5,k)
        rect(192,498,900,29,'211832',k,2)
        poly([(-140,525),(1105,524),(1435,606),(1435,686),(-140,692)],radial(465,576,706,'9d7965','654c4a','403043','211c35'),k,2)
        with transform(398,590,1,.185):
            for j in [94,176,264,398,593]:
                ellipse(0,0,j,j,None,'e8bb942c' if not flash else 'f1d89854',4)
            for j in range(11):
                d=j*pi/5.5;line([(0,0),(cos(d)*720,sin(d)*720)],'ebbea026',2)
        for j in range(27):
            x=rr(0,1100);y=rr(540,682)
            line([(x,y),(x+rr(40,288),y+rr(-13,22))],'20152944',rr(.5,1.8))
        ellipse(220,598,94,14,'29162a2c',k,3)
        for i in range(10):
            a=i*pi*.2; x=220+77*cos(a);y=598+10*sin(a);pts=[(x,y)]
            for j in range(r.randrange(4,8)):
                x+=rr(5,30)*cos(a)+rr(-10,10);y+=rr(1,17)*sin(a)+rr(-6,6);pts.append((x,y))
            line(pts,k,rr(.55,1.9))
        for i in range(60):
            x=rr(111,310);y=rr(589,605)
            poly([(x,y),(x+rr(0,7),y-rr(1,4)),(x+rr(6,13),y)],'3020387a')
        # Observation booth, hazard indicators and service conduit.
        poly([(-9,248),(116,277),(105,412),(-9,403)],'392940',k,4)
        poly([(-9,263),(103,292),(94,394),(-9,382)],'100d22',k,3)
        poly([(-9,282),(53,296),(42,384),(-9,381)],'463d51')
        poly([(52,312),(99,294),(93,391),(43,386)],'251a29')
        for x,y in [(108,296),(99,385),(98,339)]:circle(x,y,3,k)
        poly([(-14,514),(176,502),(175,521),(-14,536)],'252439',k,2)
        poly([(-14,531),(251,519),(250,527),(-14,553)],'a03408',k,2)
        poly([(-20,523),(93,520),(93,534),(-20,540)],'cc5a08',k,2)
        for j in range(6):
            text(150,437+12*j,'· ▨ x ▨ x ▨ x ▨',8,'efc59375')
        ellipse(144,388,7,9,None,'c87223',2)
        for j in range(12):
            a=j*pi/6;line([(144+cos(a)*10,388+sin(a)*12),(144+cos(a)*14,388+sin(a)*16)],'b86318',1.8)
        line([(166,414),(166,401),(174,389),(184,402),(184,415),(166,414),(166,402),(184,402)],'ad4c19',2)
        text(825,295,'MikoIf',28,'b29ea375')
        stripes(756,307,150,15)
        # Pump, pressure counter and chain.
        line([(1014,-42),(1030,354),(1021,365),(780,370)],k,11)
        line([(1014,-42),(1030,354),(1021,365),(780,370)],'68576388',4)
        line([(974,362),(971,306)],k,6)
        circle(971,306,13,'86707b',k,4)
        line([(961,311),(972,305)],k,3)
        line([(950,401),(952,529)],k,15)
        rect(923,438,47,51,'221935','574356',3)
        for j in range(15):ellipse(966,j*10-23,3.7 if j%2==0 else 2,8,None,k,2)
        for j in range(3):
            line([(225,405+j*3),(1068,393+j*3)],['251f36','2d4237','1b2730'][j],6)
        for x in [380,667,984]:
            rect(x,405-(x-225)*.014-7,9,23,'2f2037',k,2)
        circle(892,400,16,None,k,4)
        for a in range(0,6):line([(892,400),(892+15*cos(a*pi/3),400+15*sin(a*pi/3))],k,2)
        for x in [312,443]:
            line([(x,476),(x,522)],k,6)
            line([(x-19,476),(x,507)],'312238',4)
        rect(291,469,175,6,'644444',k,2)
        rect(319,463,49,6,'8d6650',k,2)
        rect(405,451,15,13,'063a4c',k,1)
        for i in range(5):rect(407+2.5*i,452,1,10,'5f8791')
        poly([(476,415),(532,418),(528,479),(503,486),(475,480)],'221a3566')
        poly([(486,398),(536,397),(541,450),(533,450),(533,462),(514,468),(500,463),(486,464)],'eb7405' if not flash else '827261',k,1)
        for j in range(7):
            x=491+6*j;line([(x,399),(x,462-2*cos(j))],'753113',1.5)
        if flash:
            rect(-80,-55,1500,785,'241f3af9')
            with transform(343,610,1,.177):
                ellipse(0,0,734,653,radial(0,0,734,'a18d6b','74634c','27203a00'))
                for j in [94,176,264,398,593]:circle(40,-127,j,None,'f1d89862',4)
            scratches(117,347,644,366,124)
        nursery(f,flash)
        if not flash:
            glow(605,196,191,'00a4ba',.09)
            with transform(321,405,1.23,.91,angle=47):
                rect(-405,-256,798,578,linear(0,-254,0,224,'ffc77700','ff9e5121','ffa05459','ffc88b00'))
            with transform(372,556,1,.23):
                glow(0,0,650,'ffd2ac',.56)
                ellipse(0,0,740,730,radial(0,0,714,'fffdd66e','ffeda828','fff5da00'))
            if t<5:rect(-25,-25,1450,720,alpha('eab77e',.34*(1-u(t,0,5))))
            if t<7:
                x=329+3*t;y=3+592*((t+1)/8)**3
                line([(x,y-8-15*t),(x,y)],'fcead460',2);ellipse(x,y,4,8,'e9d0a4')
            if t>=9:
                ellipse(341,596,21+(t-9)*7,4+1.4*(t-9),None,alpha('ffebbc',.49*(1-u(t,9,16))),1.8)
                for j in range(74):
                    x=340+rr(-62,62); y=595+rr(-9,9)
                    line([(x,y),(x+rr(1,13),y-rr(-2,5))],'28153157',1.4)
        else:
            rays(342,594,f,47,30,872 if t==7 else 650,'ffebd4dd',6,.41)
            rays(342,594,f+3,18,25,551,'0c0b2077',5,.44)
            ellipse(342,594,42,9,None,'fff8df',3)
            ellipse(342,594,23,5,'d9c9ae', 'fffde7',2)
            glow(342,594,66,'fff4e8',.43)

def reaction(f):
    second=f>=1141
    t=f-1141 if second else f-1094
    r=random.Random(727);rr=r.uniform
    z=1+.08*u(t,0,17) if second else 1+.044*u(t,0,15)
    with cam(z):
        with blur(4.8):
            rect(-55,-55,930,560,linear(0,-2,0,480,'091421','2a2531','16111d'))
            if second:
                path('M468 214 Q487 185 519 204 Q550 149 581 165 Q598 142 634 158 Q664 109 700 115 Q737 109 750 128 Q795 119 835 83',None,'4f535d',4)
                poly([(80,-24),(310,-51),(245,391),(200,225),(151,171),(170,366),(42,359),(33,84)],'574439')
                poly([(48,-20),(199,-8),(194,187),(172,151),(141,213),(85,95),(26,37)],'413732')
                poly([(0,81),(126,165),(74,173),(74,279),(95,338),(119,203),(129,343),(77,342)],'131420')
                poly([(142,202),(261,253),(219,342),(202,269),(176,347)],'100f1c')
                poly([(326,-37),(492,-22),(434,315),(287,298)],'413731')
                for i in range(24):
                    x=rr(58,355);y=rr(-9,137)
                    poly([(x,y),(x+rr(2,38),y),(x+rr(-13,29),y+rr(9,93))],'18172096')
                poly([(465,212),(863,147),(856,396),(432,399)],'362a28')
                for j in range(21):line([(480+j*17,200-2*j),(521+j*17,370)],'191826',5)
                for j in range(12):line([(472,219+j*16),(843,155+j*18)],'4b4140',2)
                for j in range(81):
                    x=rr(444,820);y=rr(340,440)
                    circle(x,y,rr(7,32),r.choice(['211f24','1d2022','1c191c']))
                poly([(834,32),(696,229),(584,433),(799,244)],'aba3a927')
                rect(-51,379,937,130,'261d20cc')
            else:
                for j in range(154):circle(rr(0,814),rr(-35,84),rr(1,7),r.choice(['e7b57833','98c8ea24','a58d8052']))
                rect(-40,71,888,163,'69502f')
                for j in range(141):
                    x=rr(-43,870);y=rr(75,229)
                    poly([(x-17,y),(x+rr(6,91),y-41),(x+55,y+16),(x-55,y+63)],r.choice(['30262a','423229','524134','282329','3b3332']),'191726',2)
                for i in range(11):line([(i*82,114),(i*82+40,140),(i*82+32,152),(i*82+79,166)],'d2943555',4)
                poly([(-75,257),(128,255),(340,182),(575,210),(648,128),(850,201),(879,540),(-66,530)],'241e22')
                poly([(586,222),(685,158),(769,201),(823,308),(743,265)],'120f16')
            rect(-55,-55,930,560,'0b102337')
        from boy import boy
        face='smile' if t<(12 if second else 10) else 'smirk'
        if not second and t>=14:face='blink'
        boy(384 if second else 405,119 if second else 51,638 if second else 730,pose=('brush' if t<15 else 'relax') if second else 'pockets',face=face,phase=sat((t+1)/15),turn=-.28 if second else .35)
        if second:
            for j in range(22):
                x=rr(0,810)+1.3*t;y=rr(17,466)-t*1.19
                with transform(x,y,angle=rr(5,71)+t*3):ellipse(0,0,rr(.4,4),rr(.3,1.5),'f7d5a158')
            if 4<=t<=13:
                for j in range(7):
                    d=t-4
                    x=490+rr(-3,5)*d;y=325+rr(-5,2)*d+d*d*.92
                    ellipse(x,y,rr(1,4),rr(1,5),alpha('ffffff',1-.08*d));line([(x,y),(x-4,y-8)],'ffffff83',1)
        elif t<9:
            y=84+t*8+2*t*t
            line([(500,y-42),(500,y)],linear(0,y-42,0,y,'fffcea00','fffceab0'),2)
            poly([(500,y-12),(495,y),(505,y)],'ece0c7bc')
            ellipse(500,y,4.4,5,'d0d7f7','f5eedec0',1);circle(499,y-1,2,'fffef0')
