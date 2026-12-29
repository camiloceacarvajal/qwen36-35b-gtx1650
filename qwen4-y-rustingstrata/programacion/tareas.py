# (id, tipo, encargo, pruebas ocultas, solución de referencia)
T = []
def t(i, tipo, enc, pru, ref): T.append(dict(id=i, tipo=tipo, encargo=enc.strip(), pruebas=pru.strip(), ref=ref.strip()))

t("caida", "finanzas", """Escribe `maxima_caida(precios)`: recibe una lista de precios positivos en orden de fecha; algunos pueden ser None y se ignoran (pero los índices que devuelves son los de la lista original). Devuelve la tupla (caida, i_pico, i_valle): `caida` es la mayor caída relativa desde un máximo anterior, como número positivo entre 0 y 1. Si hay varias caídas iguales, la primera que termina; si el máximo se repite, el pico es la última vez que se tocó ese máximo antes del valle. Si nunca hay caída o no hay datos, devuelve (0.0, None, None).""",
"""
r=maxima_caida([100,120,None,60,130,90]); assert abs(r[0]-0.5)<1e-9 and r[1:]==(1,3), r
assert maxima_caida([])==(0.0,None,None); assert maxima_caida([None,1,2,3])==(0.0,None,None)
r=maxima_caida([10,10,5,10,5]); assert abs(r[0]-0.5)<1e-9 and r[1:]==(1,2), r
r=maxima_caida([None,8,4,16,4]); assert abs(r[0]-0.75)<1e-9 and r[1:]==(3,4), r""",
"""
def maxima_caida(p):
    m=im=None; b=(0.0,None,None)
    for i,x in enumerate(p):
        if x is None: continue
        if m is None or x>=m: m,im=x,i
        elif 1-x/m>b[0]: b=(1-x/m,im,i)
    return b""")

t("reparto", "finanzas", """Escribe `repartir(total, pesos)`: reparte `total` centavos (entero >= 0) según una lista de pesos no negativos. Devuelve una lista de enteros que suma exactamente `total`. Método del mayor resto: primero la parte entera de cada cuota y después un centavo a los de mayor resto; en empate, al de menor índice. Un peso 0 nunca recibe nada. Los pesos pueden ser enteros o textos decimales como "0.1" y el cálculo debe ser exacto, sin errores de coma flotante. Si la suma de pesos es 0, lanza ValueError.""",
"""
assert repartir(100,[1,1,1])==[34,33,33]; assert repartir(5,[0,1,1])==[0,3,2]
assert repartir(10,["0.1","0.2","0.3"])==[2,3,5], repartir(10,["0.1","0.2","0.3"])
assert repartir(0,[1,2])==[0,0]
assert repartir(10**20+1,[1,1])==[5*10**19+1,5*10**19]
try: repartir(5,[0,0]); assert False,"debe lanzar ValueError"
except ValueError: pass""",
"""
from fractions import Fraction as F
def repartir(total,pesos):
    p=[F(x) for x in pesos]; s=sum(p)
    if s==0: raise ValueError
    q=[total*x/s for x in p]; e=[int(x//1) for x in q]
    for i in sorted(range(len(p)),key=lambda i:(-(q[i]-e[i]),i))[:total-sum(e)]: e[i]+=1
    return e""")

t("fifo", "finanzas", """Escribe `ganancia_fifo(ops)`: `ops` es una lista de tuplas en orden de fecha. ("compra", cantidad, precio, comision), ("venta", cantidad, precio, comision) o ("split", factor), donde un split 4 multiplica por 4 las acciones que se tienen sin cambiar su costo total. La comisión de compra se suma al costo del lote y la de venta se resta de la ganancia. Las ventas consumen los lotes más antiguos primero. Devuelve (ganancia_realizada, acciones_restantes, costo_restante) como números. Vender más de lo que se tiene lanza ValueError (con tolerancia 1e-9).""",
"""
def c(a,b): assert all(abs(x-y)<1e-6 for x,y in zip(a,b)) and len(a)==3,(a,b)
c(ganancia_fifo([("compra",10,100,5),("compra",10,200,0),("venta",15,300,3)]),(15*300-3-1005-1000,5,1000))
c(ganancia_fifo([("compra",10,100,0),("split",4),("venta",20,30,0)]),(100,20,500))
c(ganancia_fifo([("compra",10,100,0),("split",2),("compra",5,60,0),("split",0.5),("venta",11,150,0)]),(11*150-1000-120,1.5,180))
c(ganancia_fifo([]),(0,0,0)); c(ganancia_fifo([("compra",0.1,10,0)]*3+[("venta",0.3,20,0)]),(3,0,0))
try: ganancia_fifo([("compra",1,1,0),("venta",2,1,0)]); assert False,"debe lanzar ValueError"
except ValueError: pass""",
"""
def ganancia_fifo(ops):
    L=[];g=0.0
    for o in ops:
        if o[0]=="compra": L.append([o[1],o[1]*o[2]+o[3]])
        elif o[0]=="split":
            for l in L: l[0]*=o[1]
        else:
            q=o[1]
            if q>sum(l[0] for l in L)+1e-9: raise ValueError
            g+=q*o[2]-o[3]
            while q>1e-9 and L:
                l=L[0];k=min(q,l[0]);co=l[1]*k/l[0];g-=co;l[0]-=k;l[1]-=co;q-=k
                if l[0]<=1e-9: L.pop(0)
    return g,sum(l[0] for l in L),sum(l[1] for l in L)""")

t("numeros", "texto", """Escribe `a_numero(texto)`: convierte un monto escrito a la chilena en float. El punto separa miles y la coma decimales. Acepta espacios alrededor y después del signo, símbolo "$" o prefijo "US$" o "CLP", negativos con "-" antes o después del símbolo, o entre paréntesis como "(1.200)", y porcentajes como "3,5%" que devuelven 0.035. "-", "" y "s/i" devuelven None. Si los miles están mal agrupados ("1.23", "12.3456") o el texto no es un número, lanza ValueError.""",
"""
for a,b in [("1.234,56",1234.56),(" $ 1.234 ",1234),("(1.200)",-1200),("-$5,5",-5.5),("$ -5,5",-5.5),("US$ 1.000.000",1e6),("CLP 12",12),("3,5%",0.035),("-0,25 %",-0.0025),("1234,5",1234.5),("0",0),("($ 3)",-3)]:
    r=a_numero(a); assert r is not None and abs(r-b)<1e-9,(a,r)
for a in ("-",""," ","s/i"): assert a_numero(a) is None,a
for a in ("1.23","12.3456","abc","1,2,3","1.234.5","$"):
    try: r=a_numero(a)
    except ValueError: continue
    assert False,(a,"debe lanzar ValueError",r)""",
"""
import re
def a_numero(t):
    t=t.strip()
    if t in("-","","s/i"): return None
    n=1
    if t[0]=="(" and t[-1]==")": n=-1;t=t[1:-1].strip()
    m=re.fullmatch(r"(-?)\\s*(?:US\\$|\\$|CLP)?\\s*(-?)\\s*(\\d{1,3}(?:\\.\\d{3})+|\\d+)(,\\d+)?\\s*(%?)",t)
    if not m or (m[1] and m[2]): raise ValueError(t)
    v=float(m[3].replace(".","")+(m[4] or "").replace(",","."))*n
    if m[1] or m[2]: v=-v
    return v/100 if m[5] else v""")

t("rut", "texto", """Escribe `rut(texto)`: valida un RUT chileno. Acepta con o sin puntos, con o sin guion, "k" minúscula o mayúscula y espacios alrededor. Si el dígito verificador es correcto devuelve el RUT en la forma "12.345.678-5" (sin ceros a la izquierda y K en mayúscula); si no es válido o tiene otros caracteres devuelve None. Dígito verificador: se multiplican los dígitos de derecha a izquierda por 2,3,4,5,6,7 y se repite la serie, se suma, y 11 - (suma mod 11) da el dígito, donde 11 es 0 y 10 es K.""",
"""
assert rut("12345678-5")=="12.345.678-5"; assert rut(" 12.345.678-5 ")=="12.345.678-5"; assert rut("123456785")=="12.345.678-5"
assert rut("12345678-6") is None; assert rut("012345678-5")=="12.345.678-5"
def dv(n):
    s=sum(int(c)*(2+i%6) for i,c in enumerate(reversed(str(n)))); r=11-s%11; return "0" if r==11 else "K" if r==10 else str(r)
k=next(n for n in range(1000000,1000100) if dv(n)=="K"); assert rut(f"{k}k")==f"{k:,}".replace(",",".")+"-K"
z=next(n for n in range(999000,999100) if dv(n)=="0"); assert rut(f"{z}-0")==f"{z:,}".replace(",",".")+"-0"
assert rut("") is None; assert rut("abc") is None; assert rut("12a45678-5") is None; assert rut("5") is None""",
"""
import re
def rut(t):
    m=re.fullmatch(r"([0-9.]*[0-9])-?([0-9kK])",t.strip())
    if not m: return None
    n=m[1].replace(".","").lstrip("0")
    if not n: return None
    r=11-sum(int(c)*(2+i%6) for i,c in enumerate(reversed(n)))%11
    d="0" if r==11 else "K" if r==10 else str(r)
    return f"{int(n):,}".replace(",",".")+"-"+d if d==m[2].upper() else None""")

t("gms", "gis", """Escribe `a_decimal(texto)`: convierte una coordenada en grados, minutos y segundos a grados decimales. Formatos: 33°27'15.5"S, 33° 27' 15,5'' S, S 33 27 15.5, 70°40.5'W (minutos decimales), 70.675 O, -70.675. La letra puede ir antes o después: N y E positivas, S, W y O (oeste) negativas. También acepta los símbolos ′ y ″ y el º. Minutos y segundos deben ser menores que 60; latitud (N/S) hasta 90 y el resto hasta 180. Si hay letra y además signo negativo, o el texto no calza, lanza ValueError.""",
"""
v=-(33+27/60+15.5/3600)
for a,b in [("33°27'15.5\\"S",v),("33° 27' 15,5'' S",v),("S 33 27 15.5",v),("33º27′15.5″S",v),("70°40.5'W",-70.675),("70.675 O",-70.675),("-70.675",-70.675),("70°40'30\\" E",70.675),("N 10",10),("-33 27 15.5",v),("-0 30 0",-0.5)]:
    r=a_decimal(a); assert abs(r-b)<1e-9,(a,r,b)
for a in ("33°60'S","33 27 60 S","91 N","181 W","-33 S","hola","","N 10 S"):
    try: r=a_decimal(a)
    except ValueError: continue
    assert False,(a,"debe lanzar ValueError",r)""",
"""
import re
def a_decimal(t):
    s=t.strip().upper().replace(",",".")
    L=re.findall("[NSEWO]",s); s=re.sub("^[NSEWO]|[NSEWO]$","",s).strip()
    if len(L)>1: raise ValueError(t)
    n=s.startswith("-"); s=s.lstrip("-") if n else s
    m=re.fullmatch(r"(\\d+(?:\\.\\d+)?)\\s*[°º]?(?:\\s*(\\d+(?:\\.\\d+)?)\\s*['′]?(?:\\s*(\\d+(?:\\.\\d+)?)\\s*(?:\\"|''|″)?)?)?",s)
    if not m or (n and L): raise ValueError(t)
    g,mi,se=(float(x or 0) for x in m.groups())
    v=g+mi/60+se/3600
    if mi>=60 or se>=60 or v>(90 if L and L[0] in "NS" else 180): raise ValueError(t)
    return -v if n or (L and L[0] in "SWO") else v""")

t("simplifica", "gis", """Escribe `simplificar(puntos, tol)`: Douglas-Peucker sobre una lista de tuplas (x, y). Conserva el primero y el último, y un punto intermedio solo si es el más lejano de su tramo y su distancia al SEGMENTO (no a la recta infinita) es mayor que `tol`. En empate, el de menor índice. Si los extremos del tramo coinciden se usa la distancia a ese punto. Debe funcionar con 50.000 puntos en el peor caso de profundidad sin error de recursión. Devuelve una lista de tuplas.""",
"""
assert simplificar([(0,0),(1,0.1),(2,0)],0.5)==[(0,0),(2,0)]; assert simplificar([(0,0),(1,1),(2,0)],0.5)==[(0,0),(1,1),(2,0)]
assert simplificar([(0,0),(10,0),(5,0)],1)==[(0,0),(10,0),(5,0)]
assert simplificar([(0,0),(3,0),(3,3),(0,0)],1)==[(0,0),(3,0),(3,3),(0,0)]
assert simplificar([],1)==[] and simplificar([(1,1)],1)==[(1,1)] and simplificar([(0,0),(0,0)],1)==[(0,0),(0,0)]
import random
a=[(i,0.0) for i in range(50000)]; assert simplificar(a,0.5)==[a[0],a[-1]]
b=[(i*1.0,1.2**i) for i in range(1800)]; r=simplificar(b,0.0); assert r[0]==b[0] and r[-1]==b[-1] and len(r)>50""",
"""
def simplificar(p,tol):
    if len(p)<3: return list(p)
    k={0,len(p)-1}; pila=[(0,len(p)-1)]
    while pila:
        a,b=pila.pop(); (x1,y1),(x2,y2)=p[a],p[b]; dx,dy=x2-x1,y2-y1; L=dx*dx+dy*dy; m=-1;im=0
        for i in range(a+1,b):
            x,y=p[i]; s=0 if L==0 else max(0,min(1,((x-x1)*dx+(y-y1)*dy)/L)); d=((x-x1-s*dx)**2+(y-y1-s*dy)**2)**.5
            if d>m: m,im=d,i
        if m>tol: k.add(im); pila+=[(a,im),(im,b)]
    return [p[i] for i in sorted(k)]""")

t("dentro", "gis", """Escribe `contiene(poligono, punto)`: `poligono` es {"exterior": [(x,y),...], "huecos": [[(x,y),...], ...]} con coordenadas enteras; los anillos pueden venir cerrados (primer punto repetido al final) o abiertos, y en cualquier sentido. Devuelve "dentro", "borde" o "fuera". El borde de un hueco es "borde" y el interior de un hueco es "fuera". Debe ser exacto cuando el punto está a la altura de un vértice.""",
"""
C={"exterior":[(0,0),(10,0),(10,10),(0,10)],"huecos":[[(3,3),(3,6),(6,6),(6,3),(3,3)]]}
for p,r in [((1,1),"dentro"),((4,4),"fuera"),((3,4),"borde"),((6,6),"borde"),((0,5),"borde"),((10,10),"borde"),((11,5),"fuera"),((1,3),"dentro"),((7,6),"dentro"),((-1,10),"fuera"),((-5,0),"fuera"),((8,3),"dentro")]: assert contiene(C,p)==r,(p,contiene(C,p),r)
D={"exterior":[(0,0),(5,5),(10,0),(5,-5),(0,0)],"huecos":[]}
for p,r in [((-1,0),"fuera"),((1,0),"dentro"),((0,0),"borde"),((2,2),"borde"),((2,3),"fuera"),((-3,5),"fuera"),((5,0),"dentro")]: assert contiene(D,p)==r,(p,contiene(D,p),r)
E={"exterior":[(0,0),(4,0),(4,4),(2,2),(0,4)],"huecos":[]}
for p,r in [((1,2),"dentro"),((2,3),"fuera"),((2,2),"borde"),((3,2),"dentro"),((-1,2),"fuera"),((-1,4),"fuera")]: assert contiene(E,p)==r,(p,contiene(E,p),r)""",
"""
def _a(a,p):
    x,y=p; d=False
    for (x1,y1),(x2,y2) in zip(a,a[1:]+a[:1]):
        c=(x2-x1)*(y-y1)-(y2-y1)*(x-x1)
        if c==0 and min(x1,x2)<=x<=max(x1,x2) and min(y1,y2)<=y<=max(y1,y2): return "borde"
        if (y1>y)!=(y2>y) and (c>0)==(y2>y1): d=not d
    return "dentro" if d else "fuera"
def contiene(g,p):
    r=_a(g["exterior"],p)
    if r!="dentro": return r
    for h in g["huecos"]:
        q=_a(h,p)
        if q!="fuera": return "borde" if q=="borde" else "fuera"
    return "dentro" """)

t("cache", "estructuras", """Escribe la clase `Cache(capacidad, vida, reloj)`: caché LRU con vencimiento. `reloj()` devuelve los segundos actuales. `get(clave, defecto=None)` devuelve el valor si existe y no venció, y lo marca como usado recientemente (no renueva su vida). `put(clave, valor)` guarda y reinicia la vida. Una entrada vence cuando pasan `vida` segundos o más desde su put. Al superar la capacidad se eliminan primero las vencidas y, si aún sobra, la usada hace más tiempo. `len(cache)` cuenta solo las no vencidas. Guardar None es válido y se distingue de no existir.""",
"""
T=[0]; c=Cache(2,10,lambda:T[0]); c.put("a",1); c.put("b",2); assert c.get("a")==1; c.put("c",3)
assert c.get("b") is None and c.get("a")==1 and c.get("c")==3 and len(c)==2
T[0]=10; assert c.get("a") is None and len(c)==0
T[0]=0; c=Cache(2,10,lambda:T[0]); c.put("v",1); T[0]=5; c.put("n",2); T[0]=9; assert c.get("v")==1; T[0]=11; c.put("x",3)
assert c.get("n")==2 and c.get("x")==3 and c.get("v","no")=="no"
c.put("z",None); assert c.get("z","d") is None and len(c)==2
T[0]=0; c=Cache(1,10,lambda:T[0]); c.put("a",1); T[0]=8; c.put("a",2); T[0]=15; assert c.get("a")==2; assert c.get("q",7)==7""",
"""
class Cache:
    def __init__(s,c,v,r): s.c,s.v,s.r,s.d=c,v,r,{}
    def _l(s):
        t=s.r()
        for k in [k for k,(_,p) in s.d.items() if t-p>=s.v]: del s.d[k]
    def get(s,k,defecto=None):
        s._l()
        if k not in s.d: return defecto
        x=s.d.pop(k); s.d[k]=x; return x[0]
    def put(s,k,v):
        s._l(); s.d.pop(k,None); s.d[k]=(v,s.r())
        while len(s.d)>s.c: del s.d[next(iter(s.d))]
    def __len__(s): s._l(); return len(s.d)""")

t("orden", "estructuras", """Escribe `ordenar(deps)`: `deps` es un diccionario tarea -> lista de tareas que deben ir antes (algunas pueden aparecer solo como dependencia). Devuelve la lista de todas las tareas en un orden válido, siempre eligiendo la alfabéticamente menor entre las disponibles. Si hay un ciclo, lanza ValueError cuyo atributo args[0] es una lista con un ciclo concreto [a, b, ..., a] donde cada tarea depende de la siguiente. Las dependencias repetidas en una lista cuentan una vez. Debe soportar cadenas de 5.000 tareas.""",
"""
assert ordenar({"c":["a"],"b":[],"a":[]})==["a","b","c"]; assert ordenar({"a":["z"],"b":[]})==["b","z","a"]; assert ordenar({})==[]
assert ordenar({"a":["b","b"],"b":[]})==["b","a"]
n=5000; r=ordenar({f"{i:05}":[f"{i+1:05}"] for i in range(n)}); assert r[0]==f"{n:05}" and len(r)==n+1
for d in ({"a":["b"],"b":["c"],"c":["a"],"x":["a"],"0":[]},{"a":["a"]},{"p":["q"],"q":["r","s"],"r":[],"s":["q"]},{f"{i:05}":[f"{(i+1)%5000:05}"] for i in range(5000)}):
    try: ordenar(d)
    except ValueError as e: c=e.args[0]
    else: assert False,"debe lanzar ValueError"
    assert isinstance(c,list) and len(c)>1 and c[0]==c[-1] and all(b in d[a] for a,b in zip(c,c[1:])),str(c)[:200]""",
"""
import heapq
def ordenar(deps):
    d={k:set(v) for k,v in deps.items()}
    for v in list(d.values()):
        for x in v: d.setdefault(x,set())
    u={k:[] for k in d}; n={k:len(v) for k,v in d.items()}
    for k,v in d.items():
        for x in v: u[x].append(k)
    h=[k for k in d if n[k]==0]; heapq.heapify(h); r=[]
    while h:
        k=heapq.heappop(h); r.append(k)
        for x in u[k]:
            n[x]-=1
            if n[x]==0: heapq.heappush(h,x)
    if len(r)==len(d): return r
    f=set(d)-set(r); k=min(f); c=[];p={}
    while k not in p: p[k]=len(c); c.append(k); k=min(x for x in d[k] if x in f)
    raise ValueError(c[p[k]:]+[k])""")

t("expresion", "texto", """Escribe `evaluar(texto, variables)`: evalúa una expresión aritmética sin usar eval, exec, compile ni el módulo ast. Operadores + - * / ^ con paréntesis, menos y más unarios, números como 3, 2.5 o .5, y nombres que se buscan en `variables`. ^ es asociativo a la derecha y ata más que el menos unario a su izquierda (-2^2 = -4), pero se acepta 2^-1 = 0.5. Funciones max(a,b,...), min(a,b,...) y abs(a). Cualquier error de sintaxis lanza ValueError y un nombre desconocido lanza KeyError.""",
"""
for a,b in [("1+2*3",7),("-2^2",-4),("2^3^2",512),("2^-1",.5),("(1+2)*-3",-9),("8/4/2",1),("10-3-2",5),("max(1,x,2)*2",10),("abs(-3)+min(4,2)",5),("--3",3),(".5+2.5",3),("2*x^2",50),("-x+1",-4),("max(1,min(9,7))",7),("-(2+1)^2",-9),(" 3 ",3)]:
    r=evaluar(a,{"x":5}); assert abs(r-b)<1e-9,(a,r,b)
for a in ("1+","(1","1 2","","1)","*3","max(","2 $ 3","1..2","abs(1","max()"):
    try: r=evaluar(a,{})
    except ValueError: continue
    assert False,(a,"debe lanzar ValueError",r)
try: evaluar("y+1",{}); assert False,"debe lanzar KeyError"
except KeyError: pass""",
"""
import re
def evaluar(t,V):
    k=[];i=0
    while i<len(t):
        if t[i].isspace(): i+=1;continue
        m=re.compile(r"\\d+\\.?\\d*|\\.\\d+|[A-Za-z_]\\w*|[-+*/^(),]").match(t,i)
        if not m: raise ValueError(t)
        k.append(m[0]);i=m.end()
    k.append("$");p=0
    def v(): return k[p]
    def s():
        nonlocal p; p+=1; return k[p-1]
    def e(x):
        if s()!=x: raise ValueError(t)
    def suma():
        a=mul()
        while v() in "+-": a=a+mul() if s()=="+" else a-mul()
        return a
    def mul():
        a=un()
        while v() in "*/": a=a*un() if s()=="*" else a/un()
        return a
    def un():
        if v()=="-": s(); return -un()
        if v()=="+": s(); return un()
        a=at()
        if v()=="^": s(); return a**un()
        return a
    def at():
        x=s()
        if x=="(": a=suma(); e(")"); return a
        if x[0].isdigit() or x[0]=="." : return float(x)
        if x[0].isalpha() or x[0]=="_":
            if v()=="(" and x in("max","min","abs"):
                s(); L=[suma()]
                while v()==",": s(); L.append(suma())
                e(")")
                if x=="abs" and len(L)!=1: raise ValueError(t)
                return abs(L[0]) if x=="abs" else (max if x=="max" else min)(L)
            return V[x]
        raise ValueError(t)
    a=suma()
    if v()!="$": raise ValueError(t)
    return a""")

t("habiles", "fechas", """Escribe `sumar_habiles(fecha, n, feriados)`: `fecha` es datetime.date, `n` un entero que puede ser negativo o 0 y `feriados` un conjunto de date. Devuelve la fecha que está n días hábiles después (o antes). Sábados, domingos y feriados no son hábiles. Con n = 0 devuelve la misma fecha si es hábil o, si no, el siguiente día hábil. Si la fecha de partida no es hábil y n > 0, el primer día hábil posterior cuenta como 1; con n < 0, el primer hábil anterior cuenta como -1. Debe responder en menos de 3 segundos con n = 500000 y fechas dentro del rango de date; si se sale del rango deja que salte OverflowError.""",
"""
from datetime import date as D
import time
f={D(2026,12,25),D(2027,1,1)}
for a,n,b in [(D(2026,12,24),1,D(2026,12,28)),(D(2026,12,26),0,D(2026,12,28)),(D(2026,12,25),0,D(2026,12,28)),(D(2026,12,26),1,D(2026,12,28)),(D(2026,12,27),-1,D(2026,12,24)),(D(2026,12,28),-1,D(2026,12,24)),(D(2026,12,31),1,D(2027,1,4)),(D(2026,12,23),0,D(2026,12,23)),(D(2026,12,21),10,D(2027,1,6))]:
    r=sumar_habiles(a,n,f); assert r==b,(a,n,r,b)
t0=time.time(); r=sumar_habiles(D(2,1,1),500000,f); assert time.time()-t0<3 and r.year==1918,r""",
"""
from datetime import timedelta as d
def sumar_habiles(x,n,f):
    h=lambda y:y.weekday()<5 and y not in f
    u=d(1 if n>=0 else -1)
    if n==0:
        while not h(x): x+=u
        return x
    k=abs(n)
    while k:
        x+=u
        if h(x): k-=1
    return x""")

t("adelanto", "corregir", """Este código calcula señales de compra y tiene errores. La señal del día t debe usar SOLO datos hasta el día t-1 (incluido): compara el cierre de t-1 con la media de los `n` cierres que terminan en t-1 (incluido t-1). La señal es 1 si el cierre es mayor que la media, 0 si no, y None si no hay n cierres anteriores disponibles. No debe modificar la lista de entrada.

```python
def senales(cierres, n=3):
    cierres.reverse()
    out = []
    for t in range(len(cierres)):
        if t < n - 1:
            out.append(None)
            continue
        media = sum(cierres[t-n:t+1]) / n
        out.append(1 if cierres[t] >= media else 0)
    return out
```

Devuelve la función `senales` corregida.""",
"""
a=[1,2,3,4,1,1,9]; b=list(a); r=senales(a); assert r==[None,None,None,1,1,0,0],r; assert a==b
assert senales([5,5,5,5,5],2)==[None,None,0,0,0]; assert senales([])==[]; assert senales([1,2],3)==[None,None]
assert senales([1,2,3],1)==[None,0,0]""",
"""
def senales(c,n=3):
    return [None if t<n else int(c[t-1]>sum(c[t-n:t])/n) for t in range(len(c))]""")

t("concurrente", "corregir", """Este código debe pedir varias direcciones a la vez con un máximo de `maximo` pedidos simultáneos, reintentar hasta `intentos` veces en total cada una si `pedir(url)` lanza una excepción, y devolver una lista en el mismo orden que `urls` con el resultado, o con la última excepción (como objeto) si fallaron todos los intentos. asyncio.CancelledError no se debe atrapar. Tiene errores.

```python
import asyncio

async def descargar(urls, pedir, maximo=3, intentos=2):
    resultados = []
    async def una(url):
        async with asyncio.Semaphore(maximo):
            for i in range(intentos):
                try:
                    resultados.append(await pedir(url))
                except BaseException as e:
                    if i == intentos:
                        resultados.append(e)
    await asyncio.gather(*[una(u) for u in urls])
    return resultados
```

Devuelve la función `descargar` corregida, con sus imports.""",
"""
import asyncio
act=mx=0; cu={}
async def pedir(u):
    global act,mx
    act+=1; mx=max(mx,act); cu[u]=cu.get(u,0)+1
    try:
        await asyncio.sleep(0.03 if u%2 else 0.01)
        if u==4: raise RuntimeError(f"n{cu[u]}")
        if u==5 and cu[u]==1: raise KeyError(1)
        return u*10
    finally: act-=1
r=asyncio.run(descargar([1,2,3,4,5,6,7,1],pedir,3,2))
assert [r[i] for i in (0,1,2,4,5,6,7)]==[10,20,30,50,60,70,10],r; assert isinstance(r[3],RuntimeError) and r[3].args==("n2",),r
assert mx==3,("simultáneos",mx); assert cu=={1:2,2:1,3:1,4:2,5:2,6:1,7:1},cu; assert asyncio.run(descargar([],pedir))==[]
n=0
async def canc(u):
    global n
    n+=1; raise asyncio.CancelledError()
async def m():
    try: await descargar([1],canc,1,3)
    except asyncio.CancelledError: return "ok"
assert asyncio.run(m())=="ok" and n==1,"CancelledError"; """,
"""
import asyncio
async def descargar(urls,pedir,maximo=3,intentos=2):
    s=asyncio.Semaphore(maximo)
    async def una(u):
        async with s:
            for i in range(intentos):
                try: return await pedir(u)
                except Exception as e: x=e
            return x
    return list(await asyncio.gather(*[una(u) for u in urls]))""")

t("sql_ultimo", "sql", """En SQLite existe `precios(ticker TEXT, fecha TEXT, cierre REAL)` (fecha AAAA-MM-DD, una fila por ticker y fecha, cierre puede ser NULL). Escribe una función de Python `consulta()` que devuelva el texto de UNA consulta SQL que entregue, por cada ticker que tenga al menos dos cierres no nulos: ticker, fecha del último cierre no nulo, ese cierre, y la variación porcentual respecto del cierre no nulo anterior, redondeada a 2 decimales. Orden: variación de mayor a menor y luego ticker.""",
"""
import sqlite3
c=sqlite3.connect(":memory:"); c.execute("create table precios(ticker TEXT, fecha TEXT, cierre REAL)")
c.executemany("insert into precios values(?,?,?)",[("D","2026-12-22",50),("D","2026-12-23",None),("D","2026-12-24",55),("D","2026-12-26",None),("B","2026-12-24",100),("B","2026-12-23",90),("B","2026-12-22",200),("E","2026-12-24",10),("E","2026-12-23",None),("F","2026-12-23",300),("F","2026-12-24",299),("A","2026-12-01",20),("A","2026-12-20",22),("N","2026-12-20",None)])
r=c.execute(consulta()).fetchall(); assert r==[("B","2026-12-24",100.0,11.11),("A","2026-12-20",22.0,10.0),("D","2026-12-24",55.0,10.0),("F","2026-12-24",299.0,-0.33)],r""",
"""
def consulta():
    return '''with x as (select ticker,fecha,cierre,lag(cierre) over(partition by ticker order by fecha) a,row_number() over(partition by ticker order by fecha desc) n from precios where cierre is not null)
    select ticker,fecha,cierre,round((cierre/a-1)*100,2) v from x where n=1 and a is not null order by v desc,ticker'''""")

t("sql_racha", "sql", """En SQLite existe `ventas(dia TEXT, monto REAL)` con a lo más una fila por día (AAAA-MM-DD); faltan días. Escribe una función de Python `consulta()` que devuelva el texto de UNA consulta SQL que entregue las rachas de días de calendario consecutivos con monto mayor que 0: inicio, fin, cantidad de días y suma de montos. Solo rachas de 2 días o más, ordenadas por cantidad de días de mayor a menor y luego por inicio.""",
"""
import sqlite3
c=sqlite3.connect(":memory:"); c.execute("create table ventas(dia TEXT, monto REAL)")
c.executemany("insert into ventas values(?,?)",[("2026-12-31",5),("2027-01-01",6),("2027-01-02",0),("2027-01-03",1),("2027-01-04",2),("2027-01-05",3),("2027-01-07",9),("2026-02-28",1),("2026-03-01",1),("2026-06-01",-4),("2026-06-02",4),("2026-06-03",None)])
r=c.execute(consulta()).fetchall(); assert r==[("2027-01-03","2027-01-05",3,6.0),("2026-02-28","2026-03-01",2,2.0),("2026-12-31","2027-01-01",2,11.0)],r""",
"""
def consulta():
    return '''with x as (select dia,monto,julianday(dia)-row_number() over(order by dia) g from ventas where monto>0)
    select min(dia),max(dia),count(*) n,sum(monto) from x group by g having count(*)>1 order by n desc,min(dia)'''""")

t("diferencias", "estructuras", """Escribe `diferencias(a, b)`: compara dos estructuras tipo JSON (dict, list, str, números, bool, None) y devuelve una lista ordenada por ruta de tuplas (ruta, tipo, antes, despues). Tipos: "agregado" (antes None), "quitado" (despues None) y "cambiado". La ruta usa puntos para claves e índices entre corchetes: "a.b[2].c"; la raíz es "". Las listas se comparan posición por posición. True y 1 son distintos, pero 1 y 1.0 son iguales. Si cambia el tipo de contenedor es un solo "cambiado" en esa ruta. Un agregado o quitado se informa una vez, sin entrar en su contenido.""",
"""
assert diferencias({"a":1},{"a":1.0})==[]; assert diferencias({"a":1},{"a":True})==[("a","cambiado",1,True)]
r=diferencias({"a":{"b":[1,2,{"c":3}]},"z":1},{"a":{"b":[1,5,{"c":4},7]},"n":{"k":1}})
assert r==[("a.b[1]","cambiado",2,5),("a.b[2].c","cambiado",3,4),("a.b[3]","agregado",None,7),("n","agregado",None,{"k":1}),("z","quitado",1,None)],r
assert diferencias([1],{"a":1})==[("","cambiado",[1],{"a":1})]; assert diferencias([1,2],[1])==[("[1]","quitado",2,None)]
assert diferencias({"a":None},{})==[("a","quitado",None,None)]; assert diferencias({"a":{}},{"a":[]})==[("a","cambiado",{},[])]
assert diferencias(3,4)==[("","cambiado",3,4)]; assert diferencias([[1]],[[2]])==[("[0][0]","cambiado",1,2)]; assert diferencias({"a":None},{"a":0})==[("a","cambiado",None,0)]""",
"""
def diferencias(a,b):
    o=[]
    def f(r,a,b):
        if isinstance(a,dict) and isinstance(b,dict):
            for k in {**a,**b}:
                q=f"{r}.{k}" if r else str(k)
                if k not in a: o.append((q,"agregado",None,b[k]))
                elif k not in b: o.append((q,"quitado",a[k],None))
                else: f(q,a[k],b[k])
        elif isinstance(a,list) and isinstance(b,list):
            for i in range(max(len(a),len(b))):
                q=f"{r}[{i}]"
                if i>=len(a): o.append((q,"agregado",None,b[i]))
                elif i>=len(b): o.append((q,"quitado",a[i],None))
                else: f(q,a[i],b[i])
        elif isinstance(a,bool)!=isinstance(b,bool) or a!=b: o.append((r,"cambiado",a,b))
    f("",a,b); return sorted(o,key=lambda x:x[0])""")

t("json_en_texto", "texto", """Escribe `extraer_json(texto)`: devuelve la lista de todos los objetos JSON ({...}) de primer nivel que aparecen dentro de un texto cualquiera, ya convertidos a dict y en orden. Las llaves dentro de cadenas y las comillas escapadas no deben confundirlo. Si algo que empieza con { no es JSON válido, se ignora esa llave y se sigue buscando desde el carácter siguiente (puede haber un objeto válido adentro). No devuelve por separado los objetos anidados dentro de uno válido.""",
"""
assert extraer_json('hola {"a":1} y {"b":{"c":2}} fin')==[{"a":1},{"b":{"c":2}}]
assert extraer_json('x {"a":"}{"} y')==[{"a":"}{"}]; assert extraer_json(r'{"a":"\\"}"} z')==[{"a":'"}'}]
assert extraer_json('{mal {"a":1} }')==[{"a":1}]; assert extraer_json('nada')==[]; assert extraer_json('{"a":1')==[]
assert extraer_json('```json\\n{"a":[{"b":1},{"c":2}]}\\n``` {}')==[{"a":[{"b":1},{"c":2}]},{}]; assert extraer_json('{"a":1}{"b":2}')==[{"a":1},{"b":2}]""",
"""
import json
def extraer_json(t):
    o=[];i=0;D=json.JSONDecoder()
    while (i:=t.find("{",i))>=0:
        try: x,i=D.raw_decode(t,i); o.append(x)
        except ValueError: i+=1
    return o""")

t("ema", "numerico", """Escribe `ema(x, n)` con numpy: `x` es un arreglo 1-D de floats que puede tener NaN al principio y en medio. Media exponencial con alfa = 2/(n+1), que parte con el promedio simple de los primeros n valores no NaN, ubicado en la posición del n-ésimo valor no NaN; antes de eso el resultado es NaN. Después, en una posición con NaN en `x` el resultado repite la media anterior. Si hay menos de n valores válidos, todo es NaN. Devuelve un arreglo nuevo del mismo largo y no modifica `x`.""",
"""
import numpy as np
N=np.nan
def c(a,b): a=np.asarray(a); assert a.shape==(len(b),) and np.allclose(a,b,equal_nan=True),(a,b)
c(ema(np.array([1.,2,3,4,5]),3),[N,N,2,3,4]); x=np.array([N,1,N,2,3,N,7]); y=x.copy(); c(ema(x,3),[N,N,N,N,2,2,4.5]); assert np.array_equal(x,y,equal_nan=True)
c(ema(np.array([1.,2]),3),[N,N]); c(ema(np.array([]),3),[]); c(ema(np.array([N,5.,6]),1),[N,5,6])""",
"""
import numpy as np
def ema(x,n):
    x=np.asarray(x,float); r=np.full(len(x),np.nan); v=[];m=None;a=2/(n+1)
    for i,q in enumerate(x):
        if m is None:
            if not np.isnan(q):
                v.append(q)
                if len(v)==n: m=sum(v)/n
        elif not np.isnan(q): m+=a*(q-m)
        if m is not None: r[i]=m
    return r""")

t("cuadro", "gis", """Escribe `teselas(oeste, sur, este, norte, zoom)`: devuelve la lista ordenada de tuplas (x, y) de las teselas web (esquema XYZ, Web Mercator, y=0 al norte) que tocan un rectángulo en grados WGS84. Si oeste > este, el rectángulo cruza el antimeridiano (180°). Las latitudes se recortan a ±85.05112878. Las x van de 0 a 2^zoom - 1 y nunca se sale de rango (longitud 180 exacta pertenece a la última columna). Sin teselas repetidas.""",
"""
assert teselas(-180,-90,180,90,0)==[(0,0)]; assert teselas(-180,-90,180,90,1)==[(0,0),(0,1),(1,0),(1,1)]
assert teselas(-70.7,-33.5,-70.6,-33.4,10)==[(310,612),(310,613),(311,612),(311,613)],teselas(-70.7,-33.5,-70.6,-33.4,10)
assert teselas(170,10,-170,20,3)==[(0,3),(7,3)],teselas(170,10,-170,20,3); assert teselas(180,0.1,180,1,2)==[(3,1)]
r=teselas(1,-1,-1,1,1); assert r==[(0,0),(0,1),(1,0),(1,1)],r""",
"""
from math import *
def teselas(o,s,e,n,z):
    N=2**z; L=85.05112878
    fx=lambda l:min(N-1,max(0,floor((l+180)/360*N)))
    def fy(a):
        a=radians(max(-L,min(L,a))); return min(N-1,max(0,floor((1-asinh(tan(a))/pi)/2*N)))
    X=set(range(fx(o),fx(e)+1)) if o<=e else set(range(fx(o),N))|set(range(0,fx(e)+1))
    return sorted((x,y) for x in X for y in range(fy(n),fy(s)+1))""")

t("parche", "texto", """Escribe `aplicar(original, parche)`: aplica un parche en formato unificado (un solo archivo) a un texto y devuelve el texto nuevo. El parche puede traer líneas "--- ", "+++ " antes del primer bloque; cada bloque empieza con "@@ -a,b +c,d @@" (",b" y ",d" son opcionales y valen 1; puede haber texto después del segundo @@). Las líneas empiezan con espacio (contexto), "-" o "+". Si el contexto o una línea quitada no coincide exactamente en la posición a indicada, lanza ValueError. Con b = 0, las líneas se insertan después de la línea a. Los textos terminan en salto de línea o son vacíos.""",
"""
import difflib,random
def d(a,b,n=3): return "".join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),"a","b",n=n))
o="a\\nb\\nc\\nd\\ne\\nf\\ng\\nh\\ni\\nj\\n"
for n in "a\\nB\\nc\\nd\\ne\\nf\\ng\\nh\\nI\\nI2\\nj\\n","b\\nc\\nd\\ne\\nf\\ng\\nh\\ni\\nj\\nk\\n","","-- x\\n"+o+"++ y\\n":
    for k in (0,1,3):
        r=aplicar(o,d(o,n,k)); assert r==n,(k,r,n)
assert aplicar("",d("","x\\ny\\n"))=="x\\ny\\n"; r=aplicar("-- x\\nb\\n",d("-- x\\nb\\n","b\\n++ z\\n")); assert r=="b\\n++ z\\n",r
assert aplicar(o,d(o,o.replace("e","E")).replace("@@\\n","@@ def f():\\n"))==o.replace("e","E")
for m in ("a\\nX\\nc\\n","a\\n"):
    try: aplicar(m,d("a\\nb\\nc\\n","a\\nb\\nC\\n")); assert False,"debe lanzar ValueError"
    except ValueError: pass
R=random.Random(1)
for _ in range(100):
    a=[R.choice("abcde")+"\\n" for _ in range(R.randint(0,30))]; b=[x for x in a if R.random()>.2]
    for _ in range(3): b.insert(R.randint(0,len(b)),R.choice("xyz")+"\\n")
    a,b="".join(a),"".join(b); assert aplicar(a,d(a,b,R.randint(0,3)))==b""",
"""
import re
def aplicar(o,p):
    o=o.splitlines(True);L=p.splitlines(True);r=[];i=0;k=0
    while k<len(L):
        m=re.match(r"@@ -(\\d+)(?:,(\\d+))? \\+(\\d+)(?:,(\\d+))? @@",L[k]);k+=1
        if not m: continue
        a=int(m[1]);b=int(m[2] or 1);d=int(m[4] or 1);q=a if b==0 else a-1
        if q<i or q>len(o): raise ValueError
        r+=o[i:q];i=q
        while b>0 or d>0:
            if k>=len(L): raise ValueError
            c,x=L[k][0],L[k][1:];k+=1
            if c in " -":
                if i>=len(o) or o[i]!=x: raise ValueError
                i+=1;b-=1
            if c in " +": r.append(x);d-=1
    return "".join(r+o[i:])""")

t("eventos", "estructuras", """Escribe `ocupacion(reservas, capacidad)`: `reservas` es una lista de (inicio, fin, personas) con enteros e intervalo [inicio, fin) (una reserva que termina a las 5 no choca con otra que empieza a las 5). Devuelve una tupla (maximo, tramos): el máximo de personas simultáneas y la lista de tramos (inicio, fin) lo más largos posible donde las personas superan estrictamente `capacidad`, en orden y sin partir un tramo aunque el número de personas cambie dentro. Ignora las reservas con fin <= inicio. Debe servir para 200.000 reservas en pocos segundos.""",
"""
assert ocupacion([],5)==(0,[]); assert ocupacion([(0,5,3),(5,9,3)],3)==(3,[]); assert ocupacion([(0,5,3),(5,9,3)],2)==(3,[(0,9)])
r=ocupacion([(0,10,2),(2,4,2),(3,8,1),(6,7,5),(9,9,50),(8,3,50)],2); assert r==(8,[(2,8)]),r
r=ocupacion([(0,10,2),(2,4,2),(6,7,5)],3); assert r==(7,[(2,4),(6,7)]),r
import time,random; R=random.Random(1); L=[(a,a+R.randint(1,50),1) for a in (R.randint(0,10**6) for _ in range(200000))]; t0=time.time(); ocupacion(L,3); assert time.time()-t0<8""",
"""
def ocupacion(rs,cap):
    d={}
    for a,b,n in rs:
        if b>a: d[a]=d.get(a,0)+n; d[b]=d.get(b,0)-n
    m=c=0;o=[];s=None
    for t in sorted(d):
        c+=d[t];m=max(m,c)
        if c>cap and s is None: s=t
        elif c<=cap and s is not None: o.append((s,t));s=None
    return m,o""")

