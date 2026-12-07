using System;
using System.Reflection;
using HarmonyLib;
using Verse;

namespace YJ.MurimRealmBalance
{
    [StaticConstructorOnStartup]
    public static class RealmBalance
    {
        static readonly float[] Caps={1f,1.05f,1.10f,1.20f,1.35f,1.50f,1.75f,2f,2.50f};
        static Func<Pawn,int> tier;
        static RealmBalance()
        {
            try
            {
                var realm=AccessTools.TypeByName("RimMurim.RealmUtility");
                var projectile=AccessTools.TypeByName("RimMurim.MurimProjectileScaling");
                if(realm==null){Log.Error("[Murim Realm Balance] RealmUtility missing");return;}
                var getter=AccessTools.Method(realm,"GetTierIndex",new[]{typeof(Pawn)});
                if(getter==null){Log.Error("[Murim Realm Balance] GetTierIndex missing");return;}
                tier=(Func<Pawn,int>)Delegate.CreateDelegate(typeof(Func<Pawn,int>),getter);
                var h=new Harmony("yj.rimmurim.realmbalance");
                int n=0;
                foreach(var name in new[]{"PowerFactor","RangedPowerFactor"})
                    if(Patch(h,AccessTools.Method(realm,name,new[]{typeof(Pawn)})))n++;
                if(projectile!=null)
                    foreach(var m in AccessTools.GetDeclaredMethods(projectile))
                    {
                        var args=m.GetParameters();
                        if(m.Name=="RealmScale"&&m.IsStatic&&m.ReturnType==typeof(float)&&args.Length>0&&args[0].ParameterType==typeof(Pawn))
                            if(Patch(h,m))n++;
                    }
                Log.Message("[Murim Realm Balance] Realm damage caps installed: "+n+"/3. Existing lower factors preserved.");
            }
            catch(Exception e){Log.Error("[Murim Realm Balance] "+e);}
        }
        static bool Patch(Harmony h,MethodInfo m)
        {
            if(m==null)return false;
            try
            {
                var post=new HarmonyMethod(typeof(RealmBalance),nameof(Cap)){priority=Priority.Last};
                h.Patch(m,postfix:post);return true;
            }
            catch(Exception e){Log.Warning("[Murim Realm Balance] "+m.Name+": "+e);return false;}
        }
        public static void Cap(Pawn __0,ref float __result)
        {
            if(__0==null||tier==null)return;
            int i=tier(__0);
            if(i>=0&&i<Caps.Length)__result=Math.Min(__result,Caps[i]);
        }
    }
}
