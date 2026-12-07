from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1: raise RuntimeError("Expected one match: "+old[:120])
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v013','yj.rimmurim.cheonma.v014')
rep('0.1.3 Harmony initialization','0.1.4 Harmony initialization')
# Direct observation of successful cost payment; separate from native dash and strike handlers.
rep('''            Patch(typeof(CompAbilityEffect_NaegongCost), "get_CostAmount", post:"Cost");''','''            Patch(typeof(CompAbilityEffect_NaegongCost), "get_CostAmount", post:"Cost");
            Patch(typeof(CompAbilityEffect_NaegongCost), "Apply", post:"OnCostPaid");''')
rep('''        static void Cost(CompAbilityEffect_NaegongCost __instance,ref float __result)''','''        static void OnCostPaid(CompAbilityEffect_NaegongCost __instance,LocalTargetInfo __0,LocalTargetInfo __1)
        {
            if(!__instance.PaidForCurrentCast)return;
            var p=Caster(__instance);var f=Form(__instance);
            if(Is(f,"Gunrim")||Is(f,"Pacheon"))
                CheonmaPresentation.CastEffect(p,f,__0,__1,"cost");
        }
        static void Cost(CompAbilityEffect_NaegongCost __instance,ref float __result)''')
# Capture the native strike route too, if the original uses ExecuteHit rather than the patched Apply.
rep('''                    if(id=="Mahabalteukma") Wave(caster);''','''                    if(id=="Pacheon")CheonmaPresentation.AddRift(victim);
                    if(id=="Mahabalteukma") Wave(caster);''')
# No duplicate immediate pressure from old observers: queue the arrival for the next tick.
rep('''            Log.Message("[Cheonma pressure] "+p.LabelShort+" tier="+t+" radius="+radius+" nearby="+nearby+" hostileApplied="+affected);
            Fx(p,"RingWhite",radius*2f);''','''            Log.Message("[Cheonma pressure] "+p.LabelShort+" tier="+t+" radius="+radius+" nearby="+nearby+" hostileApplied="+affected);
            if(Prefs.DevMode)Messages.Message("Gunrim: radius "+radius+", pressure "+affected+"/"+nearby,MessageTypeDefOf.NeutralEvent,false);
            Fx(p,"RingWhite",radius*2f);''')
rep('''                    Remove(v,"Pressure");
                    var x=Set(v,"Pressure",Math.Max(.001f,t/8f),360);
                    if(x!=null)affected++;
                    if(Prefs.DevMode)Log.Message("[Cheonma pressure] "+v.LabelShort+" applied="+(x!=null)+" severity="+(x?.Severity??0)+" ticks="+(x==null?0:TimeLeft(x)));''','''                    var def=DefDatabase<HediffDef>.GetNamedSilentFail(P+"Hediff_Pressure");
                    if(def==null){Log.Error("[Cheonma pressure] Pressure Def missing");continue;}
                    var x=v.health.hediffSet.GetFirstHediffOfDef(def);
                    if(x!=null)v.health.RemoveHediff(x);
                    x=HediffMaker.MakeHediff(def,v);
                    x.Severity=Math.Max(.001f,t/8f);
                    v.health.AddHediff(x);
                    var actual=v.health.hediffSet.GetFirstHediffOfDef(def);
                    if(actual!=null)affected++;
                    Log.Message("[Cheonma pressure] "+v.LabelShort+" applied="+(actual!=null)+" severity="+(actual?.Severity??0)+" ticks="+(actual==null?0:TimeLeft(actual)));''')
# Strike damage is unchanged. Only the presentation is captured independently.
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
rep('''        public static void AddRift(Pawn p)
        {
            if(p?.Map==null)return;
            var comp=p.Map.GetComponent<CheonmaPresentation>();
            var pos=p.DrawPos;
            comp?.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,rift=true});''','''        public static void AddRift(Pawn p)
        {
            if(p?.Map==null)return;
            AddRiftAt(p.Map,p.DrawPos,"strike");
        }
        public static void AddRiftAt(Map map,Vector3 pos,string source)
        {
            if(map==null)return;
            var comp=map.GetComponent<CheonmaPresentation>();
            int tick=Find.TickManager.TicksGame;
            if(comp!=null)
            {
                if(comp.lastRiftTick==tick && (comp.lastRiftPos-pos).sqrMagnitude<1f)return;
                comp.lastRiftTick=tick;comp.lastRiftPos=pos;
                comp.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,rift=true});
            }''')
rep('''try{FleckMaker.Static(pos,p.Map,def,14f);}''','''try{FleckMaker.Static(pos,map,def,14f);}''')
rep('''            Log.Message("[Cheonma Pacheon FX] scheduled mapComponent="+(comp!=null)+" fleckDef="+(def!=null));''','''            Log.Message("[Cheonma Pacheon FX] source="+source+" scheduled mapComponent="+(comp!=null)+" fleckDef="+(def!=null));
            if(Prefs.DevMode)Messages.Message("Pacheon FX: "+source,MessageTypeDefOf.NeutralEvent,false);''')
rep('''        static Material dark,light,red,white;''','''        static Material dark,light,red,white,riftTexture;
        int lastRiftTick=-100;
        Vector3 lastRiftPos;''')
rep('''                    if(!e.rendered){e.rendered=true;Log.Message("[Cheonma Pacheon FX] rendering");}''','''                    if(!e.rendered){e.rendered=true;Log.Message("[Cheonma Pacheon FX] rendering");}
                    if(riftTexture==null)riftTexture=Make("Cheonma/KuroKumo/PacheonHorizontal");''')
rep('''                    CheonmaRift.Draw(e.pos,14f,1.35f,90f,age);''','''                    CheonmaRift.Draw(e.pos,14f,1.35f,90f,age);
                    // Draw the same composite texture via the successful combo renderer.
                    // Square transparent texture includes a thin horizontal slash.
                    pos.y+=.015f;
                    Draw(riftTexture,pos,14f*Mathf.Max(.20f,reveal),14f,0,fade);''')
rep('''            Main.ApplyPressure(pawn);''','''            comp.QueueArrival(pawn,pawn.Position,"teleport");''')
idx=s.index('        public override void MapComponentTick()')
s=s[:idx]+r'''
        class Arrival
        {
            public IntVec3 destination;
            public int due,expire;
            public string source;
        }
        readonly Dictionary<Pawn,Arrival> arrivals=new Dictionary<Pawn,Arrival>();
        readonly Dictionary<Pawn,int> lastPressure=new Dictionary<Pawn,int>();
        readonly Dictionary<Pawn,int> lastCooldown=new Dictionary<Pawn,int>();
        static readonly System.Reflection.PropertyInfo CooldownProperty=HarmonyLib.AccessTools.Property(typeof(Ability),"CooldownTicksRemaining");
        static readonly System.Reflection.FieldInfo CooldownField=HarmonyLib.AccessTools.Field(typeof(Ability),"cooldownTicksRemaining");
        static AbilityDef GunrimDef=>DefDatabase<AbilityDef>.GetNamedSilentFail("YJ_Cheonma_Ability_Gunrim");
        public static void CastEffect(Pawn p,string form,LocalTargetInfo target,LocalTargetInfo dest,string source)
        {
            if(p==null||p.Map==null||p.Dead)return;
            var comp=p.Map.GetComponent<CheonmaPresentation>();
            if(form=="YJ_Cheonma_Ability_Gunrim")
            {
                IntVec3 cell=dest.IsValid?dest.Cell:target.Cell;
                if(target.IsValid&&target.Cell!=p.Position)cell=target.Cell;
                if(comp!=null)comp.QueueArrival(p,cell,source);
            }
            else if(form=="YJ_Cheonma_Ability_Pacheon"&&target.IsValid)
            {
                var pos=target.Thing is Pawn victim&&victim.Spawned?victim.DrawPos:target.Cell.ToVector3Shifted();
                AddRiftAt(p.Map,pos,source);
            }
        }
        void QueueArrival(Pawn p,IntVec3 dest,string source)
        {
            int tick=Find.TickManager.TicksGame;
            if(lastPressure.TryGetValue(p,out int last)&&tick-last<30)return;
            if(arrivals.TryGetValue(p,out var prior))
            {
                if(dest.IsValid&&source!="cooldown")prior.destination=dest;
                return;
            }
            arrivals[p]=new Arrival{destination=dest,due=tick+1,expire=tick+20,source=source};
            Log.Message("[Cheonma pressure] queued source="+source+" destination="+dest);
        }
        void ObserveCooldown(int tick)
        {
            var def=GunrimDef;
            if(def==null||(CooldownProperty==null&&CooldownField==null))return;
            foreach(var pawn in map.mapPawns.AllPawnsSpawned)
            {
                if(pawn.Dead||pawn.abilities==null)continue;
                var a=pawn.abilities.GetAbility(def,false);
                if(a==null)continue;
                int now;
                try {now=Convert.ToInt32(CooldownProperty?.GetValue(a,null)??CooldownField?.GetValue(a)??0);}
                catch {continue;}
                if(lastCooldown.TryGetValue(pawn,out int prev)&&now>prev+10)
                    QueueArrival(pawn,IntVec3.Invalid,"cooldown");
                lastCooldown[pawn]=now;
            }
        }
        void ProcessArrivals(int tick)
        {
            foreach(var p in new List<Pawn>(arrivals.Keys))
            {
                var a=arrivals[p];
                if(!p.Spawned||p.Map!=map||p.Dead){arrivals.Remove(p);continue;}
                if(tick<a.due)continue;
                // A successful cost/ability cast may move in a queued native action.
                // Wait for the specified destination, or use actual current location after the confirmed cooldown.
                if(a.destination.IsValid&&p.Position!=a.destination&&tick<a.expire)continue;
                if(a.destination.IsValid&&p.Position!=a.destination&&a.source!="cooldown")
                {arrivals.Remove(p);Log.Warning("[Cheonma pressure] destination not reached: "+p.LabelShort);continue;}
                arrivals.Remove(p);
                if(lastPressure.TryGetValue(p,out int last)&&tick-last<30)continue;
                lastPressure[p]=tick;
                Main.ApplyPressure(p);
            }
            if(tick%600==0)
            {
                foreach(var p in new List<Pawn>(lastCooldown.Keys))if(!p.Spawned||p.Map!=map)lastCooldown.Remove(p);
                foreach(var p in new List<Pawn>(lastPressure.Keys))if(tick-lastPressure[p]>600)lastPressure.Remove(p);
            }
        }
'''+s[idx:]
rep('''            int tick=Find.TickManager.TicksGame;
            foreach(var p in new List<Pawn>(watches.Keys))''','''            int tick=Find.TickManager.TicksGame;
            if(tick%3==0)ObserveCooldown(tick);
            ProcessArrivals(tick);
            foreach(var p in new List<Pawn>(watches.Keys))''')
p.write_text(s,encoding="utf-8")
(root/"Source/CheonmaCastEffect.cs").write_text(r"""
using System.Linq;
using RimWorld;
using Verse;
using RimMurim;
namespace YJ.Cheonma
{
    public class CompProperties_CheonmaCastEffect : CompProperties_AbilityEffect
    {
        public CompProperties_CheonmaCastEffect(){compClass=typeof(CompAbilityEffect_CheonmaCastEffect);}
    }
    public class CompAbilityEffect_CheonmaCastEffect : CompAbilityEffect
    {
        public override void Apply(LocalTargetInfo target,LocalTargetInfo dest)
        {
            base.Apply(target,dest);
            if(parent?.EffectComps?.OfType<CompAbilityEffect_NaegongCost>().Any(c=>c.PaidForCurrentCast)!=true)return;
            CheonmaPresentation.CastEffect(parent.pawn,parent.def.defName,target,dest,"direct-comp");
        }
    }
}
""",encoding="utf-8")
p=root/"RimMurimCheonma/Defs/Abilities.xml"
tree=ET.parse(p)
for a in tree.getroot().findall("AbilityDef"):
    if a.findtext("defName") in ("YJ_Cheonma_Ability_Gunrim","YJ_Cheonma_Ability_Pacheon"):
        comps=a.find("comps")
        comps.insert(1,ET.Element("li",Class="YJ.Cheonma.CompProperties_CheonmaCastEffect"))
ET.indent(tree,space="  ");tree.write(p,encoding="utf-8",xml_declaration=True)
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.3","0.1.4"),encoding="utf-8")
print("Cheonma 0.1.4: independent cast effects, cooldown fallback, direct horizontal texture rendering")
