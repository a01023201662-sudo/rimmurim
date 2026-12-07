from pathlib import Path
import sys, re, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1: raise RuntimeError("Expected one match: "+old[:120])
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v012','yj.rimmurim.cheonma.v013')
rep('0.1.2 Harmony initialization','0.1.3 Harmony initialization')
# Keep the proven dash movement, independently observe its successful arrival.
rep('''            __state=Caster(__instance)?.Position??IntVec3.Invalid;
            if(!Is(Form(__instance),"Gunrim"))return;''','''            __state=Caster(__instance)?.Position??IntVec3.Invalid;
            if(!Is(Form(__instance),"Gunrim"))return;
            var dashPawn=Caster(__instance);
            if(dashPawn?.Map!=null)
            {
                var destination=__0.IsValid?__0.Cell:__1.Cell;
                CheonmaPresentation.WatchDash(dashPawn,__state,destination,Paid(__instance));
            }''')
rep('''            if(p.Position==__state)return;
            int t=Tier(a);float radius=PressureRadius[t];
            foreach(var v in p.Map.mapPawns.AllPawnsSpawned.ToList())
                if(!v.Dead&&IsEnemy(p,v)&&v.Position.DistanceTo(p.Position)<=radius)
                {
                    Remove(v,"Pressure");
                    Set(v,"Pressure",Math.Max(.001f,t/8f),360);
                }
            Fx(p,"RingWhite",radius*2f);''','''            var dest=__1.IsValid?__1.Cell:__0.Cell;
            if(p.Position!=__state || (Paid(__instance)&&dest.IsValid&&p.Position==dest))
                CheonmaPresentation.ConfirmDash(p);
            else CheonmaPresentation.WatchDash(p,__state,dest,Paid(__instance));''')
# Capture actual verb execution even if original dash does not invoke the effect comp.
rep('''            Patch(auto,"Clear",post:"ClearDash");''','''            Patch(auto,"Clear",post:"ClearDash");
            Patch(typeof(Verb_CastAbility_MurimDash),"TryCastShot",pre:"WatchDashVerb",post:"FinishDashVerb");
            Patch(typeof(Pawn),"Notify_Teleported",post:"PressureOnTeleport");''')
rep('''        static void ClearDash(){pendingDash.Clear();lastWave.Clear();}''','''        static void ClearDash(){pendingDash.Clear();lastWave.Clear();}
        static void WatchDashVerb(Verb_CastAbility_MurimDash __instance,out IntVec3 __state)
        {
            __state=IntVec3.Invalid;
            var a=VerbAbility?.GetValue(__instance) as Ability;
            if(!Is(a?.def?.defName,"Gunrim")||a.pawn?.Map==null)return;
            __state=a.pawn.Position;
            CheonmaPresentation.WatchDash(a.pawn,__state,IntVec3.Invalid,false);
        }
        static void FinishDashVerb(Verb_CastAbility_MurimDash __instance,bool __result,IntVec3 __state)
        {
            if(!__state.IsValid)return;
            var a=VerbAbility?.GetValue(__instance) as Ability;
            if(a?.pawn?.Map==null)return;
            if(__result&&a.pawn.Position!=__state)CheonmaPresentation.ConfirmDash(a.pawn);
            else if(__result)CheonmaPresentation.WatchDash(a.pawn,__state,IntVec3.Invalid,true);
        }
        static void PressureOnTeleport(Pawn __instance){CheonmaPresentation.NotifyDashTeleport(__instance);}
        internal static void ApplyPressure(Pawn p)
        {
            if(p==null||!p.Spawned||p.Dead)return;
            int t=Tier(Artist(p));float radius=PressureRadius[t];
            int nearby=0,affected=0;
            foreach(var v in p.Map.mapPawns.AllPawnsSpawned.ToList())
            {
                if(v==p||v.Dead||v.Position.DistanceTo(p.Position)>radius)continue;
                nearby++;
                if(!IsEnemy(p,v))continue;
                try
                {
                    Remove(v,"Pressure");
                    var x=Set(v,"Pressure",Math.Max(.001f,t/8f),360);
                    if(x!=null)affected++;
                    if(Prefs.DevMode)Log.Message("[Cheonma pressure] "+v.LabelShort+" applied="+(x!=null)+" severity="+(x?.Severity??0)+" ticks="+(x==null?0:TimeLeft(x)));
                }
                catch(Exception ex){Log.Error("[Cheonma pressure] "+v.LabelShort+": "+ex);}
            }
            Log.Message("[Cheonma pressure] "+p.LabelShort+" tier="+t+" radius="+radius+" nearby="+nearby+" hostileApplied="+affected);
            Fx(p,"RingWhite",radius*2f);
        }''')
# Use persisted per-target hit series; no same-tick burst.
start=s.index('                CheonmaPresentation.AddCombo(victim);',s.index('static bool ThirtyStrike'))
end=s.index('\n            }\n            return false;',start)
s=s[:start]+'''                CheonmaPresentation.ScheduleCombo(caster,victim,Math.Max(1f,damage),ap,form);'''+s[end:]
pos=s.rfind("\n    }\n}")
s=s[:pos]+'''
        internal static float ComboHit(Pawn caster,Pawn victim,float damage,float ap,string form)
        {
            string old=activeForm;activeForm=form;
            try
            {
                var result=victim.TakeDamage(new DamageInfo(DamageDefOf.Cut,damage,ap,-1f,caster));
                object dealt=DamageDealt?.GetValue(result)??DamageDealtProp?.GetValue(result,null);
                return dealt==null?-1f:Convert.ToSingle(dealt);
            }
            finally{activeForm=old;}
        }
'''+s[pos:]
# Spawn the rift before damage and never let its rendering stop the attack.
rep('''                CheonmaPresentation.AddRift(victim);''','''                try{CheonmaPresentation.AddRift(victim);}
                catch(Exception ex){Log.Error("[Cheonma Pacheon FX] "+ex);}''')
p.write_text(s,encoding="utf-8")
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.2","0.1.3"),encoding="utf-8")

# Eliminate the artificial wait (only Cheonma defs). Range, cooldown, resource cost stay identical.
p=root/"RimMurimCheonma/Defs/Abilities.xml"
tree=ET.parse(p)
for a in tree.getroot().findall("AbilityDef"):
    if a.findtext("defName","").startswith("YJ_Cheonma_Ability_"):
        e=a.find("verbProperties/warmupTime")
        if e is not None:e.text="0"
ET.indent(tree,space="  ");tree.write(p,encoding="utf-8",xml_declaration=True)

# Add reliable vanilla-fleck fallback for the horizontal image (the texture itself is 2:1).
p=root/"RimMurimCheonma/Defs/Effects.xml"
tree=ET.parse(p)
f=ET.SubElement(tree.getroot(),"FleckDef",ParentName="FleckBase")
for k,v in [("defName","YJ_Cheonma_Fleck_RiftFallback"),("altitudeLayer","MoteOverhead"),("solidTime","0.85"),("fadeOutTime","0.39")]:ET.SubElement(f,k).text=v
g=ET.SubElement(f,"graphicData")
ET.SubElement(g,"texPath").text="Cheonma/KuroKumo/PacheonHorizontal"
ET.SubElement(g,"shaderType").text="Mote"
ET.SubElement(g,"drawSize").text="(1,1)"
ET.indent(tree,space="  ");tree.write(p,encoding="utf-8",xml_declaration=True)
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
s=s.replace('''            public float phase;''','''            public float phase;
            public bool rendered;''')
s=s.replace('''            comp?.entries.Add(new Entry{pos=p.DrawPos,start=Time.realtimeSinceStartup,rift=true});''','''            var pos=p.DrawPos;
            comp?.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,rift=true});
            var def=DefDatabase<FleckDef>.GetNamedSilentFail("YJ_Cheonma_Fleck_RiftFallback");
            if(def!=null)
            {
                try{FleckMaker.Static(pos,p.Map,def,14f);}
                catch(Exception ex){Log.Warning("[Cheonma Pacheon FX] fleck fallback: "+ex);}
            }
            Log.Message("[Cheonma Pacheon FX] scheduled mapComponent="+(comp!=null)+" fleckDef="+(def!=null));''')
s=s.replace('''                    if(CheonmaRift.Draw(e.pos,14f,1.35f,90f,age))continue;''','''                    // Always draw a visible monochrome texture base. Shader success does not guarantee a visible output.
                    if(!e.rendered){e.rendered=true;Log.Message("[Cheonma Pacheon FX] rendering");}''')
s=s.replace('''                    Draw(dark,pos,14f*reveal,1.65f,0,fade);
                    pos.y+=.004f;Draw(light,pos,14f*reveal,1.15f,0,fade);''','''                    Draw(dark,pos,14f*reveal,2.3f,0,fade);
                    pos.y+=.004f;Draw(light,pos,14f*reveal,1.6f,0,fade);
                    CheonmaRift.Draw(e.pos,14f,1.35f,90f,age);''')
# Save scheduled hits as references. Transient dash watch lasts 90 ticks.
idx=s.index('        public override void MapComponentUpdate()')
s=s[:idx]+r'''
        public class HitSeries:IExposable
        {
            public Pawn caster,victim;
            public float damage,ap,total;
            public string form;
            public int attempted,positive,unknown,nextTick;
            public void ExposeData()
            {
                Scribe_References.Look(ref caster,"caster");Scribe_References.Look(ref victim,"victim");
                Scribe_Values.Look(ref damage,"damage");Scribe_Values.Look(ref ap,"ap");
                Scribe_Values.Look(ref total,"total");Scribe_Values.Look(ref form,"form");
                Scribe_Values.Look(ref attempted,"attempted");Scribe_Values.Look(ref positive,"positive");
                Scribe_Values.Look(ref unknown,"unknown");Scribe_Values.Look(ref nextTick,"nextTick");
            }
        }
        class DashWatch
        {
            public IntVec3 start,dest;
            public int expire;
            public bool paid;
        }
        List<HitSeries> hits=new List<HitSeries>();
        readonly Dictionary<Pawn,DashWatch> watches=new Dictionary<Pawn,DashWatch>();
        readonly Dictionary<Pawn,int> confirmed=new Dictionary<Pawn,int>();
        public override void ExposeData()
        {
            base.ExposeData();Scribe_Collections.Look(ref hits,"cheonmaHitSeries",LookMode.Deep);
            if(Scribe.mode==LoadSaveMode.PostLoadInit && hits==null)hits=new List<HitSeries>();
        }
        public static void ScheduleCombo(Pawn caster,Pawn victim,float damage,float ap,string form)
        {
            var comp=victim.Map?.GetComponent<CheonmaPresentation>();
            if(comp==null){Log.Error("[Cheonma 30-hit] map component missing");return;}
            comp.hits.Add(new HitSeries{caster=caster,victim=victim,damage=damage,ap=ap,form=form,nextTick=Find.TickManager.TicksGame+1});
            AddCombo(victim);
        }
        public static void WatchDash(Pawn pawn,IntVec3 start,IntVec3 dest,bool paid)
        {
            var comp=pawn.Map?.GetComponent<CheonmaPresentation>();if(comp==null)return;
            int tick=Find.TickManager.TicksGame;
            if(comp.confirmed.TryGetValue(pawn,out int last)&&tick-last<10)return;
            if(comp.watches.TryGetValue(pawn,out var w))
            {
                if(dest.IsValid)w.dest=dest;w.paid|=paid;return;
            }
            comp.watches[pawn]=new DashWatch{start=start,dest=dest,expire=tick+90,paid=paid};
        }
        public static void NotifyDashTeleport(Pawn pawn)
        {
            var comp=pawn.Map?.GetComponent<CheonmaPresentation>();
            if(comp==null||!comp.watches.TryGetValue(pawn,out var w))return;
            if(pawn.Position!=w.start&&(w.paid||!w.dest.IsValid||pawn.Position==w.dest))ConfirmDash(pawn);
        }
        public static void ConfirmDash(Pawn pawn)
        {
            var comp=pawn.Map?.GetComponent<CheonmaPresentation>();
            if(comp==null)return;
            int tick=Find.TickManager.TicksGame;
            if(comp.confirmed.TryGetValue(pawn,out int last)&&tick-last<10)return;
            comp.watches.Remove(pawn);
            comp.confirmed[pawn]=tick;
            Main.ApplyPressure(pawn);
        }
        void Finish(HitSeries h,string reason)
        {
            Log.Message("[Cheonma 30-hit] "+h.form+" -> "+(h.victim?.LabelShort??"?")+" attempted="+h.attempted+"/30, positive="+h.positive+", unknown="+h.unknown+", actualDamage="+h.total+", stop="+reason);
        }
        public override void MapComponentTick()
        {
            int tick=Find.TickManager.TicksGame;
            foreach(var p in new List<Pawn>(watches.Keys))
            {
                var w=watches[p];
                if(!p.Spawned||p.Map!=map||p.Dead||tick>w.expire){watches.Remove(p);continue;}
                // A confirmed requested destination, or a multi-cell teleport before the next tick.
                if((w.dest.IsValid&&p.Position==w.dest&&(w.paid||p.Position!=w.start))||
                    (w.paid&&w.start.IsValid&&p.Position.DistanceTo(w.start)>1.5f))
                    ConfirmDash(p);
            }
            if(tick%300==0)
                foreach(var p in new List<Pawn>(confirmed.Keys))
                    if(tick-confirmed[p]>300)confirmed.Remove(p);
            for(int i=hits.Count-1;i>=0;i--)
            {
                var h=hits[i];
                if(h==null){hits.RemoveAt(i);continue;}
                if(h.victim==null||h.victim.Dead||h.victim.Destroyed||!h.victim.Spawned||h.victim.Map!=map)
                {Finish(h,"target unavailable/dead");hits.RemoveAt(i);continue;}
                if(tick<h.nextTick)continue;
                h.attempted++;
                try
                {
                    float dealt=Main.ComboHit(h.caster,h.victim,h.damage,h.ap,h.form);
                    if(dealt<0)h.unknown++;
                    else if(dealt>0){h.positive++;h.total+=dealt;}
                }
                catch(Exception ex){Log.Error("[Cheonma 30-hit] "+ex);Finish(h,"exception");hits.RemoveAt(i);continue;}
                if(h.attempted>=30||h.victim.Dead)
                {Finish(h,h.victim.Dead?"dead":"complete");hits.RemoveAt(i);}
                else h.nextTick=tick+2;
            }
        }
'''+s[idx:]
p.write_text(s,encoding="utf-8")
print("Cheonma v0.1.3 pressure watch, independent tick series, instant casts, guaranteed visible rift base prepared")
