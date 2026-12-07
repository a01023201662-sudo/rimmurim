from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Expected one match: "+old[:120]+" count="+str(s.count(old)))
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v017','yj.rimmurim.cheonma.v018')
rep('0.1.7 Harmony initialization','0.1.8 Harmony initialization')
rep('Patch(typeof(CompAbilityEffect_MeleeStrike), "ExecuteHit", pre:"BeforeStrike", final:"EndForm");','Patch(typeof(CompAbilityEffect_MeleeStrike), "ExecuteHit", pre:"BeforeStrike", post:"AfterNativeStrike", final:"EndForm");')
rep('            CheonmaCooldown.Install(h);','            // v018 uses an explicit Command_MurimAbility subclass instead of a reflective GUI hook.')
idx=s.index('        static void BeforeProjectile(')
s=s[:idx]+'''        static void AfterNativeStrike(Pawn caster,Pawn victim,CompProperties_AbilityMeleeStrike strike)
        {
            try
            {
                foreach(var id in new[]{"Balteukma","Mahabalteukma"})
                {
                    var d=DefDatabase<AbilityDef>.GetNamedSilentFail(P+"Ability_"+id);
                    if(d?.comps!=null&&d.comps.Contains(strike))
                    {
                        CheonmaPresentation.ObserveHit(caster,victim,d.defName);
                        return;
                    }
                }
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma V018 FX] native hit: "+ex,19821810);}
        }
'''+s[idx:]
rep('''                var result=victim.TakeDamage(new DamageInfo(DamageDefOf.Cut,damage,ap,-1f,caster));
                object dealt''','''                var result=victim.TakeDamage(new DamageInfo(DamageDefOf.Cut,damage,ap,-1f,caster));
                try{CheonmaPresentation.ObserveHit(caster,victim,form);}
                catch(Exception ex){Log.WarningOnce("[Cheonma V018 FX] custom hit: "+ex,19821811);}
                object dealt''')
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
a=s.index('        class VisualSeries')
b=s.index('        public override void MapComponentTick()',a)
s=s[:a]+r'''
        // Native RimMurim MultiHitIntervalTicks = 12. Confirmed callbacks take precedence
        // over the visual-only fallback and preserve the actual attack duration.
        const int NativeInterval=12;
        class VisualTarget
        {
            public Pawn victim;
            public Vector3 lastPos;
            public int count, lastObserved;
            public bool observed, done;
        }
        class VisualCast
        {
            public Pawn caster;
            public string form;
            public Vector3 lastCenter;
            public int start,nextFallback,fallbackCount,lastRing=-100;
            public bool maha,observed;
            public readonly List<VisualTarget> targets=new List<VisualTarget>();
        }
        readonly List<VisualCast> visualCasts=new List<VisualCast>();
        static bool IsCombo(string form)=>form=="YJ_Cheonma_Ability_Balteukma"||form=="YJ_Cheonma_Ability_Mahabalteukma";
        static void DrawMaha(VisualCast cast,Map map,int tick)
        {
            if(cast.lastRing==tick)return;
            cast.lastRing=tick;
            if(cast.caster!=null&&cast.caster.Spawned&&cast.caster.Map==map)
                cast.lastCenter=cast.caster.DrawPos;
            Emit(map,cast.lastCenter,mahaPool[fxRandom.Next(mahaPool.Length)],10f,(float)fxRandom.NextDouble()*360f,.24f);
        }
        static void FinishVisual(VisualCast cast,Map map)
        {
            if(cast.maha)
            {
                if(cast.caster!=null&&cast.caster.Spawned&&cast.caster.Map==map)
                    cast.lastCenter=cast.caster.DrawPos;
                Emit(map,cast.lastCenter,"Lotus",10f,0f,.60f);
            }
            Log.Message("[Cheonma V018 FX] finished "+cast.form+" hits="+string.Join(",",cast.targets.Select(t=>t.count.ToString()))+" observed="+cast.observed+" fallback="+cast.fallbackCount);
        }
        static void FinalTarget(VisualCast cast,VisualTarget target,Map map)
        {
            if(target.done)return;
            target.done=true;
            if(!cast.maha)Emit(map,target.lastPos,"Lotus",3.6f,0f,.60f);
        }
        public static void StartVisualSequence(Pawn caster,string form,LocalTargetInfo target,string source)
        {
            if(!IsCombo(form)||caster?.Map==null||caster.Dead)return;
            try
            {
                var map=caster.Map;
                var c=map.GetComponent<CheonmaPresentation>();
                if(c==null)return;
                int tick=Find.TickManager.TicksGame;
                if(c.visualCasts.Any(v=>v.caster==caster&&v.form==form))return;
                bool area=form=="YJ_Cheonma_Ability_Mahabalteukma";
                var cast=new VisualCast{caster=caster,form=form,lastCenter=caster.DrawPos,start=tick,nextFallback=tick+NativeInterval,maha=area};
                // Start ring must not depend on target discovery or an immediate damage callback.
                if(!area)AddBalteukmaStart(caster);
                var targets=area?map.mapPawns.AllPawnsSpawned.Where(v=>v!=caster&&!v.Dead&&(caster.HostileTo(v)||v.HostileTo(caster))&&v.Position.DistanceTo(caster.Position)<=7f).ToList():
                    new List<Pawn>{target.Thing as Pawn};
                foreach(var victim in targets)
                    if(victim!=null&&!victim.Dead&&victim.Spawned&&victim.Map==map&&victim!=caster&&(caster.HostileTo(victim)||victim.HostileTo(caster)))
                        cast.targets.Add(new VisualTarget{victim=victim,lastPos=victim.DrawPos,lastObserved=tick});
                c.visualCasts.Add(cast);
                if(area)DrawMaha(cast,map,tick);
                Log.Message("[Cheonma V018 FX] cast="+form+" source="+source+" targets="+cast.targets.Count);
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma V018 FX] cast: "+ex,19821812);}
        }
        public static void ObserveHit(Pawn caster,Pawn victim,string form)
        {
            if(!IsCombo(form)||caster==null||victim==null)return;
            var map=caster.Map??victim.Map;
            var c=map?.GetComponent<CheonmaPresentation>();
            if(c==null)return;
            int tick=Find.TickManager.TicksGame;
            var cast=c.visualCasts.LastOrDefault(v=>v.caster==caster&&v.form==form);
            if(cast==null)
            {
                StartVisualSequence(caster,form,new LocalTargetInfo(victim),"actual-hit");
                cast=c.visualCasts.LastOrDefault(v=>v.caster==caster&&v.form==form);
                if(cast==null)return;
            }
            var t=cast.targets.FirstOrDefault(x=>x.victim==victim);
            if(t==null){t=new VisualTarget{victim=victim,lastPos=victim.DrawPos};cast.targets.Add(t);}
            if(t.done)return;
            cast.observed=true;t.observed=true;t.lastObserved=tick;t.count++;
            if(victim.Spawned&&victim.Map==map)t.lastPos=victim.DrawPos;
            bool final=t.count>=30||victim.Dead||victim.Destroyed;
            if(final)FinalTarget(cast,t,map);
            else if(cast.maha)DrawMaha(cast,map,tick);
            else EmitHit(map,t.lastPos,form,false);
            // Finish in MapComponentTick, after all same-tick AoE hit callbacks have run.
        }
        void TickVisuals(int tick)
        {
            for(int i=visualCasts.Count-1;i>=0;i--)
            {
                var cast=visualCasts[i];
                if(tick<=cast.start)continue;
                if(cast.caster!=null&&cast.caster.Spawned&&cast.caster.Map==map)
                    cast.lastCenter=cast.caster.DrawPos;
                foreach(var t in cast.targets)
                {
                    if(t.done)continue;
                    if(t.victim!=null&&!t.victim.Dead&&t.victim.Spawned&&t.victim.Map==map)
                        t.lastPos=t.victim.DrawPos;
                    else FinalTarget(cast,t,map);
                }
                // Real hit callbacks may arrive at native or custom intervals.
                // If there are no callbacks at all, render at the original 12-tick cadence.
                if(!cast.observed&&tick>=cast.nextFallback)
                {
                    cast.nextFallback=tick+NativeInterval;
                    cast.fallbackCount++;
                    if(cast.fallbackCount<30)
                    {
                        if(cast.maha)DrawMaha(cast,map,tick);
                        else foreach(var t in cast.targets)if(!t.done)EmitHit(map,t.lastPos,cast.form,false);
                    }
                    else foreach(var t in cast.targets)FinalTarget(cast,t,map);
                }
                // Cancelled native sequences must not leave a permanent presentation.
                if(cast.observed)
                    foreach(var t in cast.targets)
                        if(!t.done&&tick-Math.Max(t.lastObserved,cast.start)>NativeInterval*4)
                            FinalTarget(cast,t,map);
                bool complete=cast.targets.Count>0&&cast.targets.All(t=>t.done);
                if(complete||(!cast.observed&&cast.fallbackCount>=30)||tick-cast.start>600||
                    (cast.targets.Count==0&&tick-cast.start>NativeInterval*2))
                {
                    FinishVisual(cast,map);visualCasts.RemoveAt(i);
                }
            }
        }
'''+s[b:]
rep('''        public static void AddBalteukmaStart(Pawn p)
        {if(p?.Map!=null)Emit(p.Map,p.DrawPos,"Start",4.5f,0f,.34f);}''','''        public static void AddBalteukmaStart(Pawn p)
        {
            if(p?.Map==null)return;
            Emit(p.Map,p.DrawPos,"Start",10f,0f,.60f);
            Log.Message("[Cheonma V018 FX] Start ring centered on "+p.LabelShort);
        }''')
p.write_text(s,encoding="utf-8")
# Native virtual override, not a reflective Harmony search for the GUI method.
(root/"Source/CheonmaCommand.cs").write_text(r"""
using RimWorld;
using RimMurim;
using Verse;
using UnityEngine;
using System;
namespace YJ.Cheonma
{
    public class Command_CheonmaAbility : Command_MurimAbility
    {
        readonly Ability cheonmaAbility;
        static bool logged;
        public Command_CheonmaAbility(Ability ability,Pawn pawn):base(ability,pawn)
        {
            cheonmaAbility=ability;
        }
        public override GizmoResult GizmoOnGUI(Vector2 topLeft,float maxWidth,GizmoRenderParms parms)
        {
            var result=base.GizmoOnGUI(topLeft,maxWidth,parms);
            try
            {
                if(cheonmaAbility==null)return result;
                int ticks=cheonmaAbility.CooldownTicksRemaining;
                if(ticks<=0)return result;
                if(Event.current==null||Event.current.type!=EventType.Repaint)return result;
                float width=GetWidth(maxWidth);
                var rect=new Rect(topLeft.x,topLeft.y,width,75f);
                var strip=new Rect(rect.x+2,rect.y+2,rect.width-4,20f);
                var color=GUI.color;var anchor=Text.Anchor;var font=Text.Font;
                try
                {
                    GUI.color=Color.white;
                    var orange=new Color(1f,.64f,.15f,1f);
                    Widgets.DrawBoxSolid(new Rect(rect.x+1,rect.y+1,rect.width-2,2f),orange);
                    Widgets.DrawBoxSolid(new Rect(rect.x+1,rect.yMax-3,rect.width-2,2f),orange);
                    Widgets.DrawBoxSolid(new Rect(rect.x+1,rect.y+1,2f,rect.height-2),orange);
                    Widgets.DrawBoxSolid(new Rect(rect.xMax-3,rect.y+1,2f,rect.height-2),orange);
                    Widgets.DrawBoxSolid(strip,new Color(.32f,.13f,.02f,.96f));
                    GUI.color=new Color(1f,.87f,.62f);
                    Text.Anchor=TextAnchor.MiddleCenter;Text.Font=GameFont.Tiny;
                    Widgets.Label(strip,(ticks/60f).ToString("0.0")+"s");
                    if(!logged){logged=true;Log.Message("[Cheonma UI] V018 explicit command cooldown drawn");}
                }
                finally{GUI.color=color;Text.Anchor=anchor;Text.Font=font;}
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma UI] V018 "+ex,19821880);}
            return result;
        }
    }
}
""",encoding="utf-8")
p=root/"RimMurimCheonma/Defs/Abilities.xml"
t=ET.parse(p)
for a in t.getroot().findall("AbilityDef"):
    if a.findtext("defName","").startswith("YJ_Cheonma_Ability_"):
        a.find("gizmoClass").text="YJ.Cheonma.Command_CheonmaAbility"
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
p=root/"RimMurimCheonma/Defs/V016Flecks.xml"
t=ET.parse(p)
for f in t.getroot():
    n=f.findtext("defName").split("_")[-1]
    if n=="Start":
        f.find("solidTime").text="0.30";f.find("fadeOutTime").text="0.30"
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.7","0.1.8"),encoding="utf-8")
print("Cheonma v0.1.8 real hit-driven presentation and native virtual cooldown command")
