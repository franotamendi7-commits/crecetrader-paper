import audit_volbreak as A

print('#################### 2/4 SOLO (geometría limpia, pre-registrada) ####################', flush=True)
A.test_maxstat(B=80, geoms=[(0.02, 0.04)])

print('\n\n#################### TODAS LAS GEOMETRÍAS (2/4, 2/6, 3/9) ####################', flush=True)
A.test_maxstat(B=40, geoms=[(0.02, 0.04), (0.02, 0.06), (0.03, 0.09)])
