import os, re, subprocess, sys
ROOT = "/home/ubuntu-hormi/Desktop/ADS/CATT_Documentation"
OUT = ROOT + "/images/dominio"
os.makedirs(OUT, exist_ok=True)
src = open(ROOT + "/diccionario_datos_CATT_formato_CDT.tex", encoding="utf-8").read()

NAME, ATTR = {}, {}
for m in re.finditer(r"\\begin\{cdtEntidad\}\{dd(\w+)\}\{([^}]*)\}\n(.*?)\\end\{cdtEntidad\}", src, re.S):
    key, name, body = m.groups()
    NAME[key] = name
    lst = []
    for l in body.split("\n"):
        a = re.match(r"\s*\\brAttr\{(\w+)\}\{([^}]*)\}\{([^}]*)\}\{.*\}\{(Sí|No)\}\s*%\s*(\w+)", l)
        if not a: continue
        _, label, typ, req, field = a.groups()
        if typ in ("Llave foránea", "Id") and field in ("id",): continue
        if typ == "Llave foránea": continue
        if field in ("createdAt", "updatedAt", "deletedAt", "id") or label in ("Identificador",): continue
        lst.append("%s : %s%s" % (label, typ, "" if req == "Sí" else " [0..1]"))
    ATTR[key] = lst

def esc(s): return s.replace("&", "\\&").replace("_", "\\_")

HEAD = r"""\documentclass[tikz,border=6pt]{standalone}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{helvet}
\renewcommand{\familydefault}{\sfdefault}
\usetikzlibrary{shapes.multipart,arrows.meta,positioning,calc}
\begin{document}
\begin{tikzpicture}[
 cls/.style={rectangle split, rectangle split parts=2, draw=black, thick, fill=#1!10, align=left, inner sep=3pt, minimum width=3.9cm, text width=3.7cm, font=\scriptsize, rectangle split part fill={#1!30, #1!10}},
 stub/.style={rectangle, draw=black!70, thick, fill=black!8, align=center, inner sep=4pt, minimum width=3.9cm, text width=3.7cm, font=\scriptsize\bfseries},
 rel/.style={thick},
 mult/.style={font=\scriptsize, inner sep=1.5pt},
 lab/.style={font=\scriptsize\itshape, fill=white, inner sep=1.2pt, align=center}
]
"""
XS, YS = 0.92, 0.78
COL = {"u":"blue","p":"orange","g":"green","m":"yellow"}
def build(name, nodes, edges):
    nodes = {k:(round(x*XS,2),round(y*YS,2),t) for k,(x,y,t) in nodes.items()}
    s = HEAD
    for key, (x, y, kind) in nodes.items():
        if kind == "stub":
            s += "\\node[stub] (%s) at (%s,%s) {%s};\n" % (key, x, y, esc(NAME[key]))
        else:
            body = "\\\\".join("\\textminus~" + esc(a) for a in ATTR[key][:7]) or "\\ "
            s += "\\node[cls=%s] (%s) at (%s,%s) {\\centering\\textbf{%s}\\nodepart{second}%s};\n" % (COL[kind], key, x, y, esc(NAME[key]), body)
    for e in edges:
        a, b, kind, ma, mb, label = e[:6]
        opt = e[6] if len(e) > 6 else ""
        arrow = {"C": "{Diamond[length=9pt,width=6pt]}-", "A": "{Diamond[length=9pt,width=6pt,open]}-", "N": "-"}[kind]
        s += "\\draw[rel,%s%s] (%s) to node[mult,pos=0.1,auto]{%s} node[mult,pos=0.9,auto]{%s} %s (%s);\n" % (
            arrow, ("," + opt) if opt else "", a, ma, mb, ("node[lab,midway]{%s}" % label) if label else "", b)
    s += "\\end{tikzpicture}\n\\end{document}\n"
    open(os.path.join(OUT, name + ".tex"), "w", encoding="utf-8").write(s)
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"], cwd=OUT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2500:]); sys.exit(1)
    for ext in ("aux", "log"):
        try: os.remove(os.path.join(OUT, name + "." + ext))
        except OSError: pass
    print("ok", name)

def preview(name):
    subprocess.run(["pdftoppm", "-png", "-r", "80", "-singlefile", name + ".pdf", PREV + "/" + name], cwd=OUT)
PREV = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
os.makedirs(PREV, exist_ok=True)

D = {}
D["dominio-usuarios"] = (
 {"UserEmail":(-11,9,"u"),"UserPhone":(-3,9,"u"),"UserSocial":(5,9,"u"),
  "Account":(-11,0,"u"),"User":(-3,0,"u"),"Archivo":(5,0,"stub"),
  "Notification":(12,5,"m"),"PushSubscription":(12,-5,"m"),
  "Alumno":(-11,-9,"u"),"Profesor":(-3,-9,"u"),"DirectorExterno":(5,-9,"u")},
 [("User","UserEmail","C","1","0..*",""),("User","UserPhone","C","1","0..*",""),("User","UserSocial","C","1","0..*",""),
  ("User","Account","C","1","0..1",""),("Account","User","A","0..*","0..1","revisa","bend left=50"),
  ("User","Alumno","C","1","0..1",""),("User","Profesor","C","1","0..1",""),("User","DirectorExterno","C","1","0..1",""),
  ("User","Notification","C","1","0..*",""),("User","PushSubscription","C","1","0..*",""),
  ("User","Archivo","N","0..1","0..*","imagen de perfil")])

D["dominio-academico"] = (
 {"Periodo":(-9,5,"p"),"CalendarEvent":(-9,-4,"p"),
  "Academia":(-2,5,"p"),"AcademiaMiembro":(5,5,"p"),"Profesor":(12,5,"stub"),
  "PropuestaProfesor":(12,-2,"g"),"Consulta":(12,-9,"g"),"Alumno":(5,-9,"stub"),
  "PropuestaArchivo":(5,-2,"g")},
 [("Periodo","CalendarEvent","C","1","0..*",""),
  ("Academia","AcademiaMiembro","C","1","0..*",""),("Profesor","AcademiaMiembro","C","1","0..*",""),
  ("Profesor","Academia","A","0..1","0..1","jefe de","bend left=40"),
  ("Profesor","PropuestaProfesor","A","1","0..*","propone"),
  ("PropuestaProfesor","PropuestaArchivo","C","1","0..*",""),
  ("PropuestaProfesor","Consulta","C","1","0..*",""),("Alumno","Consulta","C","1","0..*","")])

D["dominio-protocolos"] = (
 {"Protocolo":(0,0,"g"),
  "Periodo":(-9,8,"stub"),"Archivo":(-3,8,"stub"),"PropuestaProfesor":(3,8,"stub"),
  "ProtocoloMiembro":(-9,2.5,"g"),"Alumno":(-9,-3,"stub"),"ProtocoloInvitacion":(-9,-8,"g"),
  "Profesor":(9,6.5,"stub"),"ProtocoloDirector":(9,1.5,"g"),"DirectorExterno":(9,-4.5,"stub"),
  "SolicitudDirectorExterno":(4,-8,"g"),"ProtocoloEvento":(-3,-8,"g")},
 [("Periodo","Protocolo","A","0..1","0..*",""),("Protocolo","Archivo","N","0..*","0..1","formato"),
  ("PropuestaProfesor","Protocolo","A","0..1","0..1","implementa"),
  ("Protocolo","ProtocoloMiembro","C","1","1..*",""),("Alumno","ProtocoloMiembro","A","1","0..*",""),
  ("Protocolo","ProtocoloInvitacion","C","1","0..*",""),("Alumno","ProtocoloInvitacion","C","1","0..*",""),
  ("Protocolo","ProtocoloDirector","C","1","1..2",""),
  ("Profesor","ProtocoloDirector","A","0..1","0..*",""),("DirectorExterno","ProtocoloDirector","A","0..1","0..*",""),
  ("ProtocoloDirector","SolicitudDirectorExterno","C","1","0..1",""),
  ("Protocolo","ProtocoloEvento","C","1","0..*","")])

D["dominio-evaluacion"] = (
 {"Protocolo":(-9,0,"stub"),"SinodalSlot":(-2,0,"g"),"Academia":(-2,7,"stub"),
  "Profesor":(11,0,"stub"),"SinodalVoluntario":(5,5.5,"g"),"SinodalEvaluacion":(5,-5.5,"g"),
  "ProtocoloDictamen":(-9,-7,"g"),"ProtocoloFormatoAnterior":(-9,7,"g")},
 [("Protocolo","SinodalSlot","C","1","3",""),("Academia","SinodalSlot","A","0..1","0..*","asignada"),
  ("SinodalSlot","SinodalVoluntario","C","1","0..*",""),("SinodalSlot","SinodalEvaluacion","C","1","0..*",""),
  ("Profesor","SinodalSlot","A","0..1","0..*","sinodal"),("Profesor","SinodalVoluntario","C","1","0..*",""),
  ("Profesor","SinodalEvaluacion","A","1","0..*",""),
  ("Protocolo","ProtocoloDictamen","C","1","0..*",""),("Protocolo","ProtocoloFormatoAnterior","C","1","0..*","")])

D["dominio-grupos"] = (
 {"Periodo":(-8,6,"stub"),"Grupo":(-8,0,"p"),"Profesor":(-4,-7,"stub"),
  "Protocolo":(0,6,"stub"),"Ejecucion":(0,0,"p"),
  "Intento":(8,0,"p"),"Alumno":(8,-7,"stub"),"CanalItem":(8,6,"stub")},
 [("Periodo","Grupo","A","1","0..*",""),("Profesor","Grupo","A","1","0..*","titular"),
  ("Grupo","Ejecucion","A","1","0..*",""),("Protocolo","Ejecucion","A","1","0..*",""),
  ("Profesor","Ejecucion","A","1","0..*","seguimiento"),
  ("Ejecucion","Intento","C","1","1..*",""),("Alumno","Intento","A","1","0..*",""),
  ("Ejecucion","CanalItem","A","1","0..*","")])

D["dominio-canal"] = (
 {"CanalReunion":(-10,8,"m"),"CanalAsistencia":(-3.3,8,"m"),"CanalTarea":(3.3,8,"m"),"CanalCriterio":(10,8,"m"),
  "Ejecucion":(-10,0,"stub"),"CanalItem":(-3.3,0,"m"),"CanalEntrega":(3.3,0,"m"),"CanalCalificacionCriterio":(10,0,"m"),
  "CanalComentario":(-10,-8,"m"),"User":(-3.3,-8,"stub"),"CanalCalificacion":(3.3,-8,"m"),"Alumno":(10,-8,"stub")},
 [("Ejecucion","CanalItem","A","1","0..*",""),
  ("CanalItem","CanalReunion","C","1","0..1",""),("CanalItem","CanalAsistencia","C","1","0..*",""),
  ("CanalItem","CanalTarea","C","1","0..1",""),("CanalTarea","CanalCriterio","C","1","0..*",""),
  ("CanalItem","CanalEntrega","C","1","0..1",""),
  ("CanalItem","CanalComentario","C","1","0..*",""),("CanalItem","CanalCalificacion","C","1","0..*",""),
  ("CanalCriterio","CanalCalificacionCriterio","C","1","0..*",""),("CanalCalificacion","CanalCalificacionCriterio","C","1","0..*",""),
  ("Alumno","CanalCalificacion","A","1","0..*",""),
  ("User","CanalItem","A","1","0..*","autor"),("User","CanalComentario","A","1","0..*","autor"),("User","CanalCalificacion","A","1","0..*","califica")])

D["dominio-comunicacion"] = (
 {"User":(0,0,"stub"),"Conversation":(-8,6,"m"),"ConversationParticipant":(-8,-2,"m"),"Message":(0,6,"m"),
  "MessageAttachment":(8,6,"m"),"Aviso":(8,-2,"m"),"AvisoArchivo":(8,-8,"m")},
 [("Conversation","ConversationParticipant","C","1","0..*",""),("User","ConversationParticipant","A","1","0..*",""),
  ("Conversation","Message","C","1","0..*",""),("User","Message","A","1","0..*","autor"),
  ("Message","MessageAttachment","C","1","0..*",""),("User","Aviso","A","1","0..*","publica"),
  ("Aviso","AvisoArchivo","C","1","0..*","")])

D["dominio-archivos"] = (
 {"Archivo":(0,0,"u"),
  "User":(-10,7.5,"stub"),"Protocolo":(-10,2.5,"stub"),"DirectorExterno":(-10,-2.5,"stub"),"SolicitudDirectorExterno":(-10,-7.5,"stub"),
  "Aviso":(10,7.5,"stub"),"AvisoArchivo":(10,2.5,"stub"),"ProtocoloDictamen":(10,-2.5,"stub"),"SinodalEvaluacion":(10,-7.5,"stub"),
  "MessageAttachment":(-5.5,9,"stub"),"CanalItemArchivo":(0,9,"stub"),"CanalEntregaArchivo":(5.5,9,"stub"),
  "ProtocoloFormatoAnterior":(-3,-9,"stub"),"PropuestaArchivo":(3,-9,"stub")},
 [("User","Archivo","N","1","0..*","sube / imagen de perfil"),
  ("Protocolo","Archivo","N","0..1","0..1","formato"),
  ("DirectorExterno","Archivo","N","0..1","2","currículum y cédula"),
  ("SolicitudDirectorExterno","Archivo","N","0..1","2","currículum y cédula"),
  ("Aviso","Archivo","N","0..1","0..2","imagen e imagen reducida"),
  ("AvisoArchivo","Archivo","N","0..1","1",""),("ProtocoloDictamen","Archivo","N","0..1","1",""),
  ("SinodalEvaluacion","Archivo","N","0..1","1",""),
  ("MessageAttachment","Archivo","N","0..1","1",""),("CanalItemArchivo","Archivo","N","0..1","1",""),
  ("CanalEntregaArchivo","Archivo","N","0..1","1",""),
  ("ProtocoloFormatoAnterior","Archivo","N","0..1","1",""),("PropuestaArchivo","Archivo","N","0..1","1","")])


for k, (n, e) in D.items():
    build(k, n, e)
    preview(k)

# ---------------- vista general: solo nombres y relaciones principales
NAME.update({"AlumnoB":"Alumno","ProfesorB":"Profesor","UserB":"Usuario","UserC":"Usuario"})
ATTR.update({"AlumnoB":[],"ProfesorB":[],"UserB":[],"UserC":[]})
def overview(name, P, E):
    s = HEAD.replace("minimum width=3.9cm, text width=3.7cm, font=\\scriptsize\\bfseries", "minimum width=3.9cm, text width=3.7cm, font=\\scriptsize\\bfseries")
    for key, (x, y, c) in P.items():
        x, y = round(x*0.9, 2), round(y*0.95, 2)
        s += "\\node[draw=black,thick,fill=%s!15,minimum width=4.3cm,text width=4.1cm,align=center,inner sep=4pt,font=\\small\\bfseries] (%s) at (%s,%s) {%s};\n" % (COL[c], key, x, y, esc(NAME[key]))
    for e in E:
        a, b, kind = e[:3]
        route = ("to[%s]" % e[3]) if len(e) > 3 else "--"
        arrow = {"C": "{Diamond[length=9pt,width=6pt]}-", "A": "{Diamond[length=9pt,width=6pt,open]}-", "N": "-"}[kind]
        s += "\\draw[rel,%s] (%s) %s (%s);\n" % (arrow, a, route, b)
    s += "\\end{tikzpicture}\n\\end{document}\n"
    open(os.path.join(OUT, name + ".tex"), "w", encoding="utf-8").write(s)
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"], cwd=OUT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2500:]); sys.exit(1)
    for ext in ("aux", "log"):
        try: os.remove(os.path.join(OUT, name + "." + ext))
        except OSError: pass
    preview(name); print("ok", name)

P = {
 "CalendarEvent":(0,0,"p"),"Periodo":(6,0,"p"),"Grupo":(12,0,"p"),"Ejecucion":(18,0,"p"),"Intento":(24,0,"p"),
 "ProfesorB":(15,-2.4,"u"),"AlumnoB":(24,-3,"u"),
 "Protocolo":(6,-4,"g"),"ProtocoloMiembro":(0,-3.5,"g"),"Alumno":(0,-6.5,"u"),"Consulta":(0,-12,"g"),
 "PropuestaProfesor":(4,-9.5,"g"),"ProtocoloDictamen":(12,-4.5,"g"),"ProtocoloDirector":(12,-7,"g"),
 "DirectorExterno":(18,-7,"u"),"Profesor":(19,-10.5,"u"),
 "SinodalSlot":(10,-11.5,"g"),"SinodalEvaluacion":(14.5,-14,"g"),
 "Academia":(24,-9.5,"p"),"AcademiaMiembro":(24,-12.5,"p"),
 "CanalItem":(18,-4.4,"m"),"CanalTarea":(24,-5.4,"m"),"CanalReunion":(24,-6.8,"m"),
 "User":(0,-15.5,"u"),"Account":(0,-18.2,"u"),"Aviso":(7,-18,"m"),"Message":(14,-18,"m"),"Conversation":(20.5,-18,"m"),
}
E = [("Periodo","CalendarEvent","C"),("Periodo","Protocolo","A"),("Periodo","Grupo","A"),("Grupo","Ejecucion","A"),
 ("Protocolo","Ejecucion","A"),("Ejecucion","Intento","C"),("AlumnoB","Intento","A"),("ProfesorB","Grupo","A"),("ProfesorB","Ejecucion","A"),
 ("Protocolo","ProtocoloMiembro","C"),("Alumno","ProtocoloMiembro","A"),("Alumno","Consulta","C"),("PropuestaProfesor","Consulta","C"),
 ("PropuestaProfesor","Protocolo","A"),("Protocolo","ProtocoloDictamen","C"),("Protocolo","ProtocoloDirector","C"),
 ("DirectorExterno","ProtocoloDirector","A"),("Profesor","ProtocoloDirector","A"),("Protocolo","SinodalSlot","C"),
 ("SinodalSlot","SinodalEvaluacion","C"),("Profesor","SinodalSlot","A"),("Profesor","SinodalEvaluacion","A"),
 ("Profesor","PropuestaProfesor","A"),("Academia","AcademiaMiembro","C"),("Profesor","AcademiaMiembro","C"),("Profesor","Academia","A"),
 ("Ejecucion","CanalItem","A"),("CanalItem","CanalTarea","C"),("CanalItem","CanalReunion","C"),
 ("User","Account","C"),("User","Alumno","C","out=180,in=180,looseness=1.6"),("User","Profesor","C"),
 ("User","Aviso","A"),("User","Message","A"),("Conversation","Message","C")]
overview("dominio-general", P, E)
