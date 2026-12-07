from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Expected one match: "+old[:120]+" count="+str(s.count(old)))
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v016','yj.rimmurim.cheonma.v017')
rep('0.1.6 Harmony initialization','0.1.7 Harmony initialization')
rep('if(Is(f,"Gunrim")||Is(f,"Pacheon")||Is(f,"Olballa"))','if(Is(f,"Gunrim")||Is(f,"Pacheon")||Is(f,"Olballa")||Is(f,"Balteukma")||Is(f,"Mahabalteukma"))')
# Visual sequence uses the paid cast as the primary trigger, with the successful strike route as backup.
rep('''            if(!area && victims.Any(v=>v!=null&&!v.Dead&&v.Spawned&&IsEnemy(caster,v)))
                CheonmaPresentation.AddBalteukmaStart(caster);''','''            CheonmaPresentation.StartVisualSequence(caster,form,target,"strike");''')
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
if "using System.Linq;" not in s:s="using System.Linq;\n"+s
rep('''            else if(form=="YJ_Cheonma_Ability_Olballa")''','''            else if(form=="YJ_Cheonma_Ability_Balteukma"||form=="YJ_Cheonma_Ability_Mahabalteukma")
                StartVisualSequence(p,form,target,source);
            else if(form=="YJ_Cheonma_Ability_Olballa")''')
rep('''                EmitHit(map,fxPos,h.form,finalHit);''','''                // Visual sequence is independent of the particular native damage route.''')
# No extra damage or gameplay RNG calls. Record last known position for dead/despawned targets.
idx=s.index('        public override void MapComponentTick()')
s=s[:idx]+r'''
        class VisualSeries
        {
            public Pawn victim;
            public Vector3 lastPos;
            public string form;
            public int count,nextTick;
        }
        readonly List<VisualSeries> visualSeries=new List<VisualSeries>();
        readonly Dictionary<Pawn,int> lastVisualCast=new Dictionary<Pawn,int>();
        public static void StartVisualSequence(Pawn caster,string form,LocalTargetInfo target,string source)
        {
            if(caster?.Map==null||caster.Dead)return;
            var map=caster.Map;
            var c=map.GetComponent<CheonmaPresentation>();
            if(c==null){Log.Warning("[Cheonma V017 FX] no map component");return;}
            int tick=Find.TickManager.TicksGame;
            if(c.lastVisualCast.TryGetValue(caster,out int previous)&&tick-previous<8)return;
            bool area=form=="YJ_Cheonma_Ability_Mahabalteukma";
            var targets=area?map.mapPawns.AllPawnsSpawned.Where(v=>v!=caster&&!v.Dead&&(caster.HostileTo(v)||v.HostileTo(caster))&&v.Position.DistanceTo(caster.Position)<=7f).ToList()
                :new List<Pawn>{target.Thing as Pawn};
            targets=targets.Where(v=>v!=null&&!v.Dead&&v.Spawned&&v.Map==map&&v!=caster&&(caster.HostileTo(v)||v.HostileTo(caster))).ToList();
            if(targets.Count==0)return;
            c.lastVisualCast[caster]=tick;
            if(!area)AddBalteukmaStart(caster);
            foreach(var victim in targets)
            {
                var v=new VisualSeries{victim=victim,lastPos=victim.DrawPos,form=form,count=1,nextTick=tick+2};
                EmitHit(map,v.lastPos,form,false);
                c.visualSeries.Add(v);
            }
            Log.Message("[Cheonma V017 FX] cast="+form+" source="+source+" targets="+targets.Count);
        }
        void TickVisuals(int tick)
        {
            for(int i=visualSeries.Count-1;i>=0;i--)
            {
                var v=visualSeries[i];
                if(tick<v.nextTick)continue;
                bool present=v.victim!=null&&!v.victim.Dead&&v.victim.Spawned&&v.victim.Map==map;
                if(present)v.lastPos=v.victim.DrawPos;
                v.count++;
                bool final=v.count>=30||!present;
                EmitHit(map,v.lastPos,v.form,final);
                if(final)
                {
                    visualSeries.RemoveAt(i);
                    Log.Message("[Cheonma V017 FX] finish="+v.form+" count="+v.count);
                }
                else v.nextTick=tick+2;
            }
            if(tick%600==0)
                foreach(var p in new List<Pawn>(lastVisualCast.Keys))
                    if(tick-lastVisualCast[p]>600)lastVisualCast.Remove(p);
        }
'''+s[idx:]
# run after damage queue so final visual on death uses last recorded position.
idx=s.index('        public override void MapComponentTick()')
end=s.index('        static readonly System.Random fxRandom',idx)
part=s[idx:end]
pos=part.rfind('        }')
part=part[:pos]+'            TickVisuals(tick);\n'+part[pos:]
s=s[:idx]+part+s[end:]
# Call the same successful NativeSprite route and keep original sprite artwork.
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaCooldown.cs"
s=p.read_text(encoding="utf-8")
rep('''                var m=AccessTools.Method(type,"GizmoOnGUIInt");
                if(m==null || !m.GetParameters().Any(p=>p.ParameterType==typeof(Rect)))''','''                var m=AccessTools.GetDeclaredMethods(type).FirstOrDefault(x=>x.Name=="GizmoOnGUI"&&x.GetParameters().Any(p=>p.ParameterType==typeof(Vector2)));
                if(m==null)''')
rep('''                var rect=__args.OfType<Rect>().FirstOrDefault();
                if(rect.width<20||rect.height<20)return;''','''                if(Event.current==null||Event.current.type!=EventType.Repaint)return;
                var topLeft=__args.OfType<Vector2>().FirstOrDefault();
                float maxWidth=__args.OfType<float>().FirstOrDefault();
                float width=75f;
                if(__instance is Gizmo gizmo && maxWidth>0f)width=gizmo.GetWidth(maxWidth);
                var rect=new Rect(topLeft.x,topLeft.y,width,75f);
                if(rect.width<20||rect.height<20)return;
                if(!drawLogged){drawLogged=true;Log.Message("[Cheonma UI] V017 actual cooldown overlay drawn");}''')
rep('''        static FieldInfo abilityField;''','''        static bool drawLogged;
        static FieldInfo abilityField;''')
# Resolve actual inherited Ability field even if it is named differently; don't require a particular property name.
rep('''                if(abilityField==null)
                    for(var t=type;t!=null && abilityField==null;t=t.BaseType)
                        abilityField=t.GetFields(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly).FirstOrDefault(f=>typeof(Ability).IsAssignableFrom(f.FieldType));''','''                if(abilityField==null||!typeof(Ability).IsAssignableFrom(abilityField.FieldType))
                {
                    abilityField=null;
                    for(var t=type;t!=null && abilityField==null;t=t.BaseType)
                        abilityField=t.GetFields(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly).FirstOrDefault(f=>typeof(Ability).IsAssignableFrom(f.FieldType));
                }''')
rep('''                Log.Message("[Cheonma UI] Cooldown overlay installed: "+m.DeclaringType+"."+m.Name);''','''                Log.Message("[Cheonma UI] V017 cooldown overlay installed: "+m.DeclaringType+"."+m.Name+" abilityField="+abilityField?.Name+" cooldown="+remainingProperty?.Name);''')
p.write_text(s,encoding="utf-8")
p=root/"RimMurimCheonma/Defs/Abilities.xml"
t=ET.parse(p)
for a in t.getroot().findall("AbilityDef"):
    if a.findtext("defName") in ("YJ_Cheonma_Ability_Balteukma","YJ_Cheonma_Ability_Mahabalteukma"):
        comps=a.find("comps");comps.insert(1,ET.Element("li",Class="YJ.Cheonma.CompProperties_CheonmaCastEffect"))
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
# Slightly extend the hit and start flecks; other successful effects remain byte-for-byte the same in structure.
p=root/"RimMurimCheonma/Defs/V016Flecks.xml"
t=ET.parse(p)
for f in t.getroot():
    n=f.findtext("defName").split("_")[-1]
    if n.startswith(("Hit","Maha")):
        f.find("solidTime").text="0.10";f.find("fadeOutTime").text="0.14"
    if n=="Start":
        f.find("solidTime").text="0.25";f.find("fadeOutTime").text="0.25"
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.6","0.1.7"),encoding="utf-8")
print("Cheonma v0.1.7 independent visual sequence and actual GUI hook")
