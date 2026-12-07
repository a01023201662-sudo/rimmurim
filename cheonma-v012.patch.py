from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1: raise RuntimeError("Expected one match: "+old[:100])
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v011','yj.rimmurim.cheonma.v012')
rep('0.1.1 Harmony initialization','0.1.2 Harmony initialization')
# Successful native teleport must not be gated by a possibly already-cleared payment flag.
rep('if(p==null||!p.Spawned||!Has(a)||!Paid(__instance))return;','if(p==null||!p.Spawned||!Has(a))return;')
rep('if(!DashValid(__instance,cell))return;','if(!Paid(__instance)||!DashValid(__instance,cell))return;')
rep('''            Fx(p,"RingWhite",radius*2f);
            foreach(var v in p.Map.mapPawns.AllPawnsSpawned.ToList())
                if(!v.Dead&&IsEnemy(p,v)&&v.Position.DistanceTo(p.Position)<=radius)
                    Set(v,"Pressure",Math.Max(.001f,t/8f),360);''','''            foreach(var v in p.Map.mapPawns.AllPawnsSpawned.ToList())
                if(!v.Dead&&IsEnemy(p,v)&&v.Position.DistanceTo(p.Position)<=radius)
                {
                    Remove(v,"Pressure");
                    Set(v,"Pressure",Math.Max(.001f,t/8f),360);
                }
            Fx(p,"RingWhite",radius*2f);''')
# Use native damage-per-hit, but implement the entire 30-hit series ourselves.
rep('''            return FinalStrike(__instance,target);''','''            if(Is(f,"Balteukma")||Is(f,"Mahabalteukma"))
                return ThirtyStrike(__instance,target,f);
            return FinalStrike(__instance,target);''')
rep('''                Fx(victim,"SlashFinal",3.2f);''','''                CheonmaPresentation.AddRift(victim);''')
# Use a direct custom renderer for repeated visual strikes; actual hits counted independently.
extra=r"""
        static bool ThirtyStrike(CompAbilityEffect_MeleeStrike c, LocalTargetInfo target,string form)
        {
            var caster=Caster(c);
            if(caster==null||!caster.Spawned||!Has(Artist(caster))||!Paid(c))return false;
            bool area=Is(form,"Mahabalteukma");
            if(HitPower==null){Log.Warning("[Cheonma] Native DamagePerHitFor missing; reverting to native strike.");return true;}
            float damage=(float)HitPower.Invoke(c,new object[]{caster});
            float ap=area?.65f:.6f;
            List<Pawn> victims=area?caster.Map.mapPawns.AllPawnsSpawned
                .Where(v=>!v.Dead&&IsEnemy(caster,v)&&v.Position.DistanceTo(caster.Position)<=7f).ToList():
                new List<Pawn>{target.Thing as Pawn};
            foreach(var victim in victims)
            {
                if(victim==null||victim.Dead||!victim.Spawned||!IsEnemy(caster,victim))continue;
                CheonmaPresentation.AddCombo(victim);
                int attempted=0,positive=0;
                float sum=0;
                for(int i=0;i<30;i++)
                {
                    if(victim.Dead||victim.Destroyed||!victim.Spawned)break;
                    attempted++;
                    var result=victim.TakeDamage(new DamageInfo(DamageDefOf.Cut,Math.Max(1f,damage),ap,-1f,caster));
                    object dealt=DamageDealt?.GetValue(result)??DamageDealtProp?.GetValue(result,null);
                    if(dealt!=null&&Convert.ToSingle(dealt)>0){positive++;sum+=Convert.ToSingle(dealt);}
                }
                if(Prefs.DevMode)Log.Message("[Cheonma 30-hit] "+form+" -> "+victim.LabelShort+": attempted="+attempted+"/30, positive="+positive+", actualDamage="+sum+", dead="+victim.Dead);
            }
            return false;
        }
"""
end=s.rfind("\n    }\n}")
if end<0:raise RuntimeError("class end")
s=s[:end]+"\n"+extra+s[end:]
p.write_text(s,encoding="utf-8")
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel
    p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.1","0.1.2"),encoding="utf-8")
(root/"Source/CheonmaRift.cs").write_text("using System;\nusing System.IO;\nusing System.Linq;\nusing System.Collections.Generic;\nusing RimWorld;\nusing Verse;\nusing UnityEngine;\nusing UnityEngine.Rendering;\n\nnamespace YJ.Cheonma\n{\n    // Adapted from AEWV KuroKumoWeapons, KuroKumoVfx.cs VoidRiftFx:\n    // original Unity 1.6 compiled shaders, texture alpha, noise, and three-pass\n    // material parameters. Only the straight cut is reproduced, no attack logic,\n    // scene-grab, arc or original mod DLL. Monochrome edge; wider map-scale cut.\n    internal static class CheonmaRift\n    {\n        private static bool tried;\n        private static Material black,core,bloom;\n        private static AssetBundle bundle;\n        private static MaterialPropertyBlock mpb;\n        private static Shader FindShader(string name)\n        {\n            var s=Shader.Find(name);\n            if(s!=null&&s.isSupported)return s;\n            if(bundle!=null)\n                return bundle.LoadAllAssets<Shader>().FirstOrDefault(x=>x!=null&&x.name==name&&x.isSupported);\n            return null;\n        }\n        private static Material Mat(Shader shader,Texture2D main,Texture2D noise,Texture2D swirl,int queue)\n        {\n            var m=new Material(shader){mainTexture=main,renderQueue=queue};\n            m.SetTexture(\"_NoiseTex\",noise);m.SetTexture(\"_ColorTex\",swirl);\n            return m;\n        }\n        private static bool Init()\n        {\n            if(tried)return black!=null&&core!=null&&bloom!=null;\n            tried=true;\n            try\n            {\n                if(FindShader(\"Map/KuroKumo_VoidRift\")==null||FindShader(\"Map/KuroKumo_VoidBeam\")==null)\n                {\n                    // Assembly location may be empty when RimWorld loads from bytes.\n                    // Resolve the installed mod root by its known package ID.\n                    var content=LoadedModManager.RunningModsListForReading.FirstOrDefault(c=>string.Equals(c.PackageId,\"yj.rimmurim.cheonma\",StringComparison.OrdinalIgnoreCase));\n                    if(content!=null)\n                    {\n                        string file=Path.Combine(content.RootDir,\"CheonmaAssets\",\"kurokumo_shaders\");\n                        if(File.Exists(file))bundle=AssetBundle.LoadFromFile(file);\n                    }\n                }\n                var b=FindShader(\"Map/KuroKumo_VoidRift\");var w=FindShader(\"Map/KuroKumo_VoidBeam\");\n                var bt=ContentFinder<Texture2D>.Get(\"Cheonma/KuroKumo/Slash_Limbus12\",false);\n                var wt=ContentFinder<Texture2D>.Get(\"Cheonma/KuroKumo/Slash_Limbus09\",false);\n                var n=ContentFinder<Texture2D>.Get(\"Cheonma/KuroKumo/Noise_Brush\",false);\n                var s=ContentFinder<Texture2D>.Get(\"Cheonma/KuroKumo/Noise_Swirl\",false);\n                if(b==null||w==null||bt==null||wt==null||n==null||s==null)\n                {Log.Warning(\"[Cheonma] Original rift shader unavailable; animated fallback.\");return false;}\n                n.wrapMode=TextureWrapMode.Repeat;s.wrapMode=TextureWrapMode.Repeat;\n                black=Mat(b,bt,n,s,3158);core=Mat(w,wt,n,s,3159);bloom=Mat(w,wt,n,s,3160);\n                mpb=new MaterialPropertyBlock();\n                Log.Message(\"[Cheonma] Original KuroKumo VoidRift/VoidBeam shaders ready.\");\n                return true;\n            }\n            catch(Exception e){Log.ErrorOnce(\"[Cheonma] Original rift initialization failed: \"+e,19410502);return false;}\n        }\n        private static void Pass(Material mat,Vector3 pos,Quaternion rot,float length,float width,float alpha,float age,float dissolve,float power,float mode)\n        {\n            mpb.Clear();\n            mpb.SetColor(\"_Color\",new Color(1f,1f,1f,Mathf.Clamp01(alpha)));\n            mpb.SetColor(\"_EdgeColor\",Color.white);\n            mpb.SetVector(\"_Params\",new Vector4(age,dissolve,power,mode));\n            Graphics.DrawMesh(MeshPool.plane10,Matrix4x4.TRS(pos,rot,new Vector3(length,1f,width)),mat,0,null,0,mpb,ShadowCastingMode.Off,false);\n        }\n        public static bool Draw(Vector3 center,float length,float width,float angleDeg,float secs)\n        {\n            if(!Init())return false;\n            try\n            {\n                // Original reveal 0.055 sec; 0.16 sec for the much longer Ultima.\n                // VoidBeam internally computes its reveal from shader age.\n                float age=secs<.16f?secs*(.055f/.16f):secs-.105f;\n                float baseLife=1.24f,overlayLife=1.12f;\n                if(secs>=baseLife)return true;\n                var pos=new Vector3(center.x,AltitudeLayer.MoteOverhead.AltitudeFor()+.042f,center.z);\n                var rot=Quaternion.AngleAxis(angleDeg-90f,Vector3.up);\n                float tBase=Mathf.Clamp01(secs/baseLife);\n                float ba=tBase<.04f?tBase/.04f:tBase<.66f?1f:1f-Mathf.Pow((tBase-.66f)/.34f,1.35f);\n                float bd=Mathf.Pow(Mathf.Clamp01((tBase-.16f)/.84f),1.15f)*.90f;\n                float bw=width*Mathf.Lerp(1.48f,.92f,tBase);\n                float head=Mathf.Clamp01(age/.055f)*1.22f;\n                Pass(black,pos,rot,length*1.08f,bw,ba,age,bd,0f,head);\n                if(secs<overlayLife)\n                {\n                    float t=Mathf.Clamp01(secs/overlayLife);\n                    float oa=t<.04f?t/.04f:t<.60f?1f:1f-Mathf.Pow((t-.60f)/.40f,1.30f);\n                    float od=Mathf.Pow(Mathf.Clamp01((t-.05f)/.95f),1.02f)*1.05f;\n                    float ow=width*Mathf.Lerp(1.02f,.56f,t);\n                    float power=3.10f*Mathf.Pow(1f-t,.72f);\n                    float glow=.72f*Mathf.Pow(1f-t,1.15f);\n                    Pass(core,pos+new Vector3(0,.004f,0),rot,length,ow,oa,age,od,power,0f);\n                    if(glow>.01f)Pass(bloom,pos+new Vector3(0,.007f,0),rot,length*1.03f,ow*1.65f,oa,age,od,glow,1f);\n                }\n                return true;\n            }\n            catch(Exception e){Log.ErrorOnce(\"[Cheonma] Original rift draw failed: \"+e,19410503);return false;}\n        }\n    }\n}\n",encoding="utf-8")
(root/"Source/CheonmaPresentation.cs").write_text(r"""
using System;
using System.Collections.Generic;
using RimWorld;
using Verse;
using UnityEngine;
using UnityEngine.Rendering;
namespace YJ.Cheonma
{
    public sealed class CheonmaPresentation : MapComponent
    {
        class Entry
        {
            public Vector3 pos;
            public Pawn pawn;
            public float start;
            public bool rift;
            public float phase;
        }
        readonly List<Entry> entries=new List<Entry>();
        static Material dark,light,red,white;
        static MaterialPropertyBlock props;
        public CheonmaPresentation(Map map):base(map){}
        public static void AddRift(Pawn p)
        {
            if(p?.Map==null)return;
            var comp=p.Map.GetComponent<CheonmaPresentation>();
            comp?.entries.Add(new Entry{pos=p.DrawPos,start=Time.realtimeSinceStartup,rift=true});
        }
        public static void AddCombo(Pawn p)
        {
            if(p?.Map==null)return;
            var comp=p.Map.GetComponent<CheonmaPresentation>();
            comp?.entries.Add(new Entry{pos=p.DrawPos,pawn=p,start=Time.realtimeSinceStartup,phase=Rand.Range(0f,360f)});
        }
        static Material Make(string path)
        {
            var tex=ContentFinder<Texture2D>.Get(path,false);
            return tex==null?null:new Material(ShaderDatabase.Transparent){mainTexture=tex};
        }
        static void Draw(Material m,Vector3 pos,float length,float width,float angle,float alpha)
        {
            if(m==null)return;
            if(props==null)props=new MaterialPropertyBlock();
            props.Clear();props.SetColor("_Color",new Color(1,1,1,Mathf.Clamp01(alpha)));
            Graphics.DrawMesh(MeshPool.plane10,Matrix4x4.TRS(pos,Quaternion.AngleAxis(angle,Vector3.up),new Vector3(length,1,width)),m,0,null,0,props,ShadowCastingMode.Off,false);
        }
        public override void MapComponentUpdate()
        {
            if(entries.Count==0)return;
            if(Find.CurrentMap!=map){entries.Clear();return;}
            float now=Time.realtimeSinceStartup;
            for(int j=entries.Count-1;j>=0;j--)
            {
                var e=entries[j];float age=now-e.start;
                if(age>=1.5f){entries.RemoveAt(j);continue;}
                if(e.rift)
                {
                    if(CheonmaRift.Draw(e.pos,14f,1.35f,90f,age))continue;
                    if(dark==null)dark=Make("Cheonma/KuroKumo/UltimaRiftBlack");
                    if(light==null)light=Make("Cheonma/KuroKumo/UltimaRiftWhite");
                    var pos=e.pos;pos.y=AltitudeLayer.MoteOverhead.AltitudeFor()+.042f;
                    float reveal=Mathf.Clamp01(age/.16f);
                    float fade=1f-Mathf.Clamp01((age-.72f)/.52f);
                    Draw(dark,pos,14f*reveal,1.65f,0,fade);
                    pos.y+=.004f;Draw(light,pos,14f*reveal,1.15f,0,fade);
                }
                else
                {
                    if(red==null)red=Make("Cheonma/SlashRed");
                    if(white==null)white=Make("Cheonma/SlashWhite");
                    var pos=e.pawn!=null&&e.pawn.Spawned?e.pawn.DrawPos:e.pos;
                    pos.y=AltitudeLayer.MoteOverhead.AltitudeFor()+.042f;
                    // 30 independent visual pulses, spread over 1.2 seconds.
                    for(int i=0;i<30;i++)
                    {
                        float elapsed=age-i*.04f;
                        if(elapsed<0||elapsed>.24f)continue;
                        float angle=e.phase+i*137.508f;
                        Draw((i%2==0)?white:red,pos+new Vector3(0,i*.0001f,0),2.6f,1.35f,angle,1f-elapsed/.24f);
                    }
                }
            }
        }
    }
}
""",encoding="utf-8")
print("Cheonma v0.1.2 source prepared")
