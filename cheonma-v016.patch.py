from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Expected one match: "+old[:120]+" count="+str(s.count(old)))
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v015','yj.rimmurim.cheonma.v016')
rep('0.1.5 Harmony initialization','0.1.6 Harmony initialization')
rep('if(Is(f,"Gunrim")||Is(f,"Pacheon"))','if(Is(f,"Gunrim")||Is(f,"Pacheon")||Is(f,"Olballa"))')
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
rep('''                comp.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,rift=true});
            }
            var def=DefDatabase<FleckDef>.GetNamedSilentFail("YJ_Cheonma_Fleck_RiftFallback");
            if(comp==null&&def!=null)
            {
                try{FleckMaker.Static(pos,map,def,14f);}
                catch(Exception ex){Log.Warning("[Cheonma Pacheon FX] fleck fallback: "+ex);}
            }''','''            }
            if(!NativeSprite(map,pos,"Pacheon",14f,0f))
            {
                var def=DefDatabase<FleckDef>.GetNamedSilentFail("YJ_Cheonma_Fleck_RiftFallback");
                if(def!=null)FleckMaker.Static(pos,map,def,14f);
                if(comp!=null)comp.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,rift=true});
            }''')
rep('''            else if(form=="YJ_Cheonma_Ability_Pacheon"&&target.IsValid)''','''            else if(form=="YJ_Cheonma_Ability_Olballa")
                AddOlballa(p);
            else if(form=="YJ_Cheonma_Ability_Pacheon"&&target.IsValid)''')
rep('''        static void Emit(Map map,Vector3 pos,string name,float size,float angle,float life)
        {
            try
            {
                var c=map?.GetComponent<CheonmaPresentation>();
                if(c==null)return;
                c.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,sprite=name,size=size,angle=angle,life=life});
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma FX] "+ex,19821501);}
        }''','''        static readonly HashSet<string> loggedSprites=new HashSet<string>();
        static bool NativeSprite(Map map,Vector3 pos,string name,float size,float angle)
        {
            if(map==null)return false;
            try
            {
                var def=DefDatabase<FleckDef>.GetNamedSilentFail("YJ_Cheonma_Fleck_V016_"+name);
                if(def==null){Log.WarningOnce("[Cheonma V016 FX] Missing FleckDef "+name,19821600+name.GetHashCode());return false;}
                var data=FleckMaker.GetDataStatic(pos,map,def,size);
                data.rotation=angle;
                map.flecks.CreateFleck(data);
                if(loggedSprites.Add(name))Log.Message("[Cheonma V016 FX] Native fleck spawned: "+name);
                return true;
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma V016 FX] "+name+": "+ex,19821601+name.GetHashCode());return false;}
        }
        static void Emit(Map map,Vector3 pos,string name,float size,float angle,float life)
        {
            if(NativeSprite(map,pos,name,size,angle))return;
            try
            {
                var c=map?.GetComponent<CheonmaPresentation>();
                if(c==null)return;
                c.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,sprite=name,size=size,angle=angle,life=life});
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma FX] "+ex,19821501);}
        }''')
rep('''        public static void AddOlballa(Pawn p)
        {if(p?.Map!=null)Emit(p.Map,p.DrawPos,"Olballa",10f,0f,.60f);}''','''        readonly Dictionary<Pawn,int> lastOlballa=new Dictionary<Pawn,int>();
        public static void AddOlballa(Pawn p)
        {
            if(p?.Map==null)return;
            var c=p.Map.GetComponent<CheonmaPresentation>();
            if(c!=null)
            {
                int tick=Find.TickManager.TicksGame;
                if(c.lastOlballa.TryGetValue(p,out int prev)&&tick-prev<10)return;
                c.lastOlballa[p]=tick;
            }
            Emit(p.Map,p.DrawPos,"Olballa",10f,0f,.60f);
        }''')
p.write_text(s,encoding="utf-8")
# Explicit FleckDefs; the deploy package supplies all of the named textures.
p=root/"RimMurimCheonma/Defs/V016Flecks.xml"
top=ET.Element("Defs")
names=["Maha%02d"%i for i in range(1,6)]+["Hit%02d"%i for i in range(1,8)]+["Lotus","Start","Olballa","Pacheon"]
for name in names:
    f=ET.SubElement(top,"FleckDef",ParentName="FleckBase")
    solid,fade=("0.06","0.10")
    if name=="Lotus":solid,fade="0.30","0.35"
    if name=="Start":solid,fade="0.14","0.20"
    if name=="Olballa":solid,fade="0.25","0.35"
    if name=="Pacheon":solid,fade="0.80","0.44"
    for k,v in [("defName","YJ_Cheonma_Fleck_V016_"+name),("altitudeLayer","MoteOverhead"),("solidTime",solid),("fadeOutTime",fade)]:ET.SubElement(f,k).text=v
    g=ET.SubElement(f,"graphicData")
    ET.SubElement(g,"texPath").text="Cheonma/V015/"+name
    ET.SubElement(g,"shaderType").text="Mote"
    ET.SubElement(g,"drawSize").text="(1,1)"
ET.indent(top,space="  ");ET.ElementTree(top).write(p,encoding="utf-8",xml_declaration=True)
p=root/"RimMurimCheonma/Defs/Abilities.xml"
t=ET.parse(p)
for a in t.getroot().findall("AbilityDef"):
    if a.findtext("defName")=="YJ_Cheonma_Ability_Olballa":
        comps=a.find("comps")
        comps.insert(1,ET.Element("li",Class="YJ.Cheonma.CompProperties_CheonmaCastEffect"))
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.5","0.1.6"),encoding="utf-8")
print("Cheonma v0.1.6 native fleck rendering")
