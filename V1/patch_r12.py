from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
s=s.replace("GREY,.018,leg,weight=.013)","GREY,.018,leg,False)\n            line('thigh left contour',[(-.13,.014,.03),(-.14,.014,-.31),(-.11,.014,-.37)],BLACK,.012,leg)\n            line('thigh right contour',[(.13,.014,.03),(.105,.014,-.32),(.075,.014,-.37)],BLACK,.012,leg)")
s=s.replace("GREY,.012,shin,weight=.012)","GREY,.012,shin,False)\n            line('shin left contour',[(-.105,.008,.03),(-.14,.008,-.27),(-.12,.008,-.33)],BLACK,.012,shin)\n            line('shin right contour',[(.10,.008,.03),(.11,.008,-.25),(.065,.008,-.34)],BLACK,.012,shin)")
# Elbow boundaries are continuous silhouettes, rather than black closed quad joints.
s=s.replace("skin if friend else cloth,-.01,fore,weight=.013)","skin if friend else cloth,-.01,fore,False)\n            line('forearm left contour',[(-.084,-.015,.03),(-.075,-.015,-.28)],BLACK,.012,fore)\n            line('forearm right contour',[(.084,-.015,.03),(.072,-.015,-.25),(.045,-.015,-.29)],BLACK,.012,fore)\n            if not friend:line('hoodie wrist cuff',[(-.075,-.017,-.28),(.045,-.017,-.29)],BLACK,.009,fore)")
s=s.replace("elif gesture=='point':aa=[1.2,.10];ff=[.3,0]", "elif gesture=='point':aa=[1.2,.10];ff=[.3,0]\n        elif gesture=='explain':aa=[-.05,.3+.07*math.sin(phase*4)];ff=[0,1.8+.12*math.sin(phase*4)]\n        elif gesture=='question':aa=[.4,-.4];ff=[2.0,-2.0]")
s=s.replace("cam_key(f,(XW+.7,1.3,2.2),(XW+2.7,5.1,1.6),32)","cam_key(f,(XW+.7,1.3,2.2),(XW+2.6,5.1,2.2),38)")
s=s.replace("hero_ext.pose(f,(XW+3.3,5.1,0),-.25,'idle',phase,1.22);friend_ext.pose(f,(XW+1.5,4.7,0),-.12,'point' if t<16.2 else 'shrug',phase,1.2)","hero_ext.pose(f,(XW+3.1,5.1,0),-.25,'idle',phase,1.22);friend_ext.pose(f,(XW+1.9,4.7,0),-.12,'explain',phase,1.2)")
s=s.replace("friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'shrug',phase,1.2,billboard=.8)","friend_ext.pose(f,(XW+1.7,2.0,0),2.85,'question',phase,1.2,billboard=.8)")
s=s.replace("cube('garage exterior apron',(G,-8,-.10),(13,14,.2),concrete)","cube('garage exterior apron',(G,-8,-.10),(13,14,.2),concrete)\ncube('park beyond garage entry',(G,-40,-.13),(50,70,.15),grass)")
s=s.replace("factory_glass=mat('factory window glass',(.7,.79,.84),0,.13)","factory_glass=mat('factory window glass',(.7,.79,.84),0,.03)")
p.write_text(s)
