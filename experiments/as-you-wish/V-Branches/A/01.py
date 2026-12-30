from model import *
p=get_prob()
np.save('p.npy',p)
write(1,'x bits random_help random_hinder help_hinder',
      ([x,x.bit_count(),*(abs(p[i,x]-p[j,x]).sum()/2 for i,j in [(0,1),(0,2),(1,2)])] for x in X))
