import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace

BG = '#181622'
PANEL = '#292538'
TEXT = '#EDE9FE'
SECONDARY = '#A9A1BF'
ACCENT = '#C4B5FD'

def izveidotGUI(macibuIlgums, pauzesIlgums, saktMacities, saktPauzi, apturetSesiju, saglabatGUIIestatijumus, atjaunotGrafiku, aizvertProgrammu,pauzetTurpinat):
    # Izveido objektu grafiskās saskarnes elementu glabāšanai.
    g=SimpleNamespace()
    # Izveido Tkinter galveno logu un saglabā atsauci uz to
    # gan objektā g, gan mainīgajā logs.
    g.logs=logs=tk.Tk()
    logs.title('Viedais mācību asistents')
    logs.geometry('850x790')
    logs.minsize(650,690)
    logs.configure(bg=BG)
    style=ttk.Style(logs)
    style.theme_use('clam')
    style.configure('.', background=PANEL, foreground=TEXT, fieldbackground=PANEL, font=('Arial',10))
    style.configure('TNotebook', background=BG, borderwidth=0)
    style.configure('TNotebook.Tab', padding=(18,10), background=BG, foreground=SECONDARY)
    style.map('TNotebook.Tab', background=[('selected',PANEL)], foreground=[('selected',ACCENT)])
    style.configure('Treeview', background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=25, borderwidth=0)
    style.configure('Treeview.Heading', background='#433B59', foreground=TEXT)
    style.configure('Horizontal.TProgressbar', troughcolor='#433B59', background=ACCENT, borderwidth=0)
    style.map('TCombobox', fieldbackground=[('readonly',PANEL)], foreground=[('readonly',TEXT)])
    style.map(
        'TCheckbutton',
        background=[('active', '#433B59')],
        foreground=[('active', '#C4B5FD')]
    )
    # Ar **kw var nodot papildu nosauktos argumentus.
    def label(parent,text='',size=11,color=TEXT,bg=PANEL,bold=False,**kw):
        return tk.Label(parent,text=text,font=('Arial',size,'bold' if bold else 'normal'),fg=color,bg=bg,**kw)
    def card(parent):
        return tk.Frame(parent,bg=PANEL,padx=14,pady=10)
    def button(parent,text,command,color='#433B59'):
        return tk.Button(parent,text=text,command=command,bg=color,fg=TEXT,activebackground='#625580',activeforeground=TEXT,relief='flat',bd=0,padx=15,pady=8,cursor='hand2')
    label(logs,'Viedais mācību asistents',20,bg=BG,bold=True).pack(anchor='w',padx=22,pady=(15,10))
    notebook=ttk.Notebook(logs)
    notebook.pack(fill='both',expand=True,padx=12,pady=(0,12))
    tabs=[]
    for name in ('Pārskats','Kamera','Statistika','Iestatījumi'):
        tab=tk.Frame(notebook,bg=BG); notebook.add(tab,text=name); tabs.append(tab)
    parskatsTab,kameraTab,statistikaTab,iestatijumiTab=tabs
    timer=card(parskatsTab); timer.pack(fill='x',padx=10,pady=(12,6))
    top=tk.Frame(timer,bg=PANEL); top.pack(fill='x')
    label(top,'Mācību sesija',11,SECONDARY).pack(side='left')
    g.kameraLabel=label(top,'Kamera tiek inicializēta',11,SECONDARY); g.kameraLabel.pack(side='right')
    g.timerLabel=label(timer,f'{macibuIlgums//60:02d}:00',44,bold=True); g.timerLabel.pack()
    g.statusLabel=label(timer,'Sesija nav aktīva',11,SECONDARY); g.statusLabel.pack()
    buttons=tk.Frame(timer,bg=PANEL); buttons.pack(pady=(10,0))
    for name,cmd,col in [('Sākt mācīties',saktMacities,"#3E704D"),('Sākt pauzi',saktPauzi,'#433B59'),('Apturēt',apturetSesiju,'#9F4665')]:
        button(buttons,name,cmd,col).pack(side='left',padx=4)
        g.pauzesPoga = button(
        buttons,
        "Pauzēt",
        pauzetTurpinat,
        "#075985"
    )

    g.pauzesPoga.pack(side="left", padx=4)    
    sensors=tk.Frame(parskatsTab,bg=BG); sensors.pack(fill='x',padx=6,pady=4)
    for c in range(2): sensors.columnconfigure(c,weight=1,uniform='sensor')
    for i,(name,attr) in enumerate([('Temperatūra','temperaturaLabel'),('Apgaismojums (%)','gaismaLabel'),('Troksnis (%)','skanaLabel')]):
        p=card(sensors); p.grid(row=i//2,column=i%2,sticky='nsew',padx=4,pady=4)
        label(p,name,11,SECONDARY).pack(anchor='w')
        w=label(p,'—',23,bold=True); w.pack(anchor='w',pady=(3,0)); setattr(g,attr,w)
    q=card(parskatsTab); q.pack(fill='x',padx=10,pady=6)
    label(q,'Mācību vides kvalitāte',12,SECONDARY).pack(anchor='w')
    g.kvalitateLabel=label(q,'—%',28,ACCENT,bold=True); g.kvalitateLabel.pack(anchor='w')
    g.progress=ttk.Progressbar(q,maximum=100,mode='determinate'); g.progress.pack(fill='x',pady=6)
    g.ieteikumiLabel=label(q,'Gaida sensoru datus…',11,justify='left',wraplength=570); g.ieteikumiLabel.pack(anchor='w',pady=3)
    cam=card(kameraTab); cam.pack(fill='both',expand=True,padx=10,pady=12)
    label(cam,'Kameras tiešraide',16,bold=True).pack(anchor='w')
    g.kamerasAttels=tk.Label(cam,bg='#100E19',fg=TEXT,text='Gaida kameras attēlu...'); g.kamerasAttels.pack(pady=18)
    g.kamerasStatuss=label(cam,'Kamera tiek inicializēta',13); g.kamerasStatuss.pack()
    label(cam,'MobileNet-SSD',10,SECONDARY).pack(pady=8)
    # Statistikas kopsavilkums, grafiks, tabula un sesijas
    summary=card(statistikaTab); summary.pack(fill='x',padx=10,pady=(10,5))
    g.statVidejaKvalitate=label(summary,'Vidējā vides kvalitāte: —',13,bold=True); g.statVidejaKvalitate.pack(side='left')
    g.statMerijumuSkaits=label(summary,'Mērījumu skaits: 0',11,SECONDARY); g.statMerijumuSkaits.pack(side='right')
    graph=card(statistikaTab); graph.pack(fill='both',expand=True,padx=10,pady=5)
    g.grafikuVeidi={'Temperatūra (°C)':'temperatura','Apgaismojums (%)':'gaisma','Troksnis (%)':'skana','Vides kvalitāte (%)':'kvalitate'}
    g.grafikaIzvele=tk.StringVar(value='Temperatūra (°C)')
    combo=ttk.Combobox(graph,textvariable=g.grafikaIzvele,values=list(g.grafikuVeidi),state='readonly',width=28); combo.pack(anchor='w')
    g.grafikaCanvas=tk.Canvas(graph,bg=PANEL,height=180,highlightthickness=0); g.grafikaCanvas.pack(fill='both',expand=True,pady=3)
    g.grafikaLegenda=label(graph,'',10,SECONDARY); g.grafikaLegenda.pack()
    table=card(statistikaTab); table.pack(fill='x',padx=10,pady=5)
    g.statTabula=ttk.Treeview(table,columns=(
    "sensors",
    "min",
    "videja",
    "max",
    "aizvietoti",
    "nederigi",
    "kvalitate"),show='headings',height=4)
    for key,title,width in [('sensors','Sensors',155),('min','Min.',65),('videja','Vid.',65),('max','Maks.',65),('kvalitate','Datu pieejamība',115)]:
        g.statTabula.heading(key,text=title); g.statTabula.column(key,width=width,minwidth=45,anchor='w' if key=='sensors' else 'center')
    g.statTabula.heading("aizvietoti", text="Aizvietoti")
    g.statTabula.heading("nederigi", text="Nederīgi")
    g.statTabula.heading("kvalitate", text="Datu kvalitāte")

    g.statTabula.column(
        "aizvietoti",
        width=85,
        minwidth=75,
        anchor="center"
    )

    g.statTabula.column(
        "nederigi",
        width=75,
        minwidth=65,
        anchor="center"
    )
    g.statTabula.pack(fill='x')
    g.statSensoruNosaukumi={k:n for n,k in g.grafikuVeidi.items() if k!='kvalitate'}
    for key,name in g.statSensoruNosaukumi.items(): g.statTabula.insert('','end',iid=key,values=(name,'—','—','—','—'))
    g.statBiezakaProblema=label(table,'Biežākā problēma: —',10,SECONDARY,wraplength=550,justify='left'); g.statBiezakaProblema.pack(anchor='w',pady=(5,0))
    sessions=card(statistikaTab); sessions.pack(fill='x',padx=10,pady=(5,10))
    for i,(name,attr,value) in enumerate([('Mācību laiks','statMacibuLaiks','00:00:00'),('Paužu laiks','statPauzuLaiks','00:00:00'),('Sesijas','statSesijuSkaits','0')]):
        sessions.columnconfigure(i,weight=1,uniform='stats'); p=tk.Frame(sessions,bg=PANEL); p.grid(row=0,column=i,sticky='ew'); label(p,name,10,SECONDARY).pack(); w=label(p,value,16,bold=True); w.pack(); setattr(g,attr,w)
    settings=card(iestatijumiTab); settings.pack(fill='x',padx=10,pady=12)
    label(settings,'Mācību sesijas iestatījumi',16,bold=True).grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,14))
    g.guiMacibuIlgums=tk.StringVar(value=str(macibuIlgums//60)); g.guiPauzesIlgums=tk.StringVar(value=str(pauzesIlgums//60))
    for i,(name,var) in enumerate([('Mācību ilgums (min)',g.guiMacibuIlgums),('Pauzes ilgums (min)',g.guiPauzesIlgums)],1):
        label(settings,name).grid(row=i,column=0,sticky='w',pady=8); ttk.Spinbox(settings,from_=1,to=99,textvariable=var,width=10).grid(row=i,column=1,padx=20)
        # Paziņojumu iestatījumi
    label(
        settings,
        'Paziņojumi',
        14,
        bold=True
    ).grid(
        row=3, column=0, columnspan=2,
        sticky='w', pady=(20, 10)
    )

    g.guiTaimeraSkana = tk.BooleanVar(value=True)
    g.guiVidesBridinajumi = tk.BooleanVar(value=True)
    g.guiBridinajumuSkana = tk.BooleanVar(value=True)

    ttk.Checkbutton(
        settings,
        text="Taimera skaņas signāli",
        variable=g.guiTaimeraSkana
    ).grid(row=4, column=0, columnspan=2,
           sticky="w", pady=5)

    ttk.Checkbutton(
        settings,
        text="Kritiskie vides brīdinājumi",
        variable=g.guiVidesBridinajumi
    ).grid(row=5, column=0, columnspan=2,
           sticky="w", pady=5)

    ttk.Checkbutton(
        settings,
        text="Kritisko brīdinājumu skaņa",
        variable=g.guiBridinajumuSkana
    ).grid(row=6, column=0, columnspan=2,
           sticky="w", pady=5)

    button(
        settings,
        'Saglabāt iestatījumus',
        saglabatGUIIestatijumus,
        '#075985'
    ).grid(
        row=7, column=0, columnspan=2,
        sticky='w', pady=12
    )

    g.iestatijumuStatuss = label(settings, '', 11)

    g.iestatijumuStatuss.grid(
        row=8, column=0, columnspan=2,
        sticky='w'
    )
    combo.bind('<<ComboboxSelected>>',lambda event: atjaunotGrafiku())
    g.grafikaCanvas.bind('<Configure>',lambda event: atjaunotGrafiku())
    logs.protocol('WM_DELETE_WINDOW',aizvertProgrammu)
    return g
