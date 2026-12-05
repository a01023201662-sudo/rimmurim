using System;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using HarmonyLib;
using RimWorld;
using Verse;
using Verse.AI;

namespace YJ.RimMurimMeditation
{
    [StaticConstructorOnStartup]
    public static class Bridge
    {
        private const string Tag = "[RimMurim Meditation] ";
        private static readonly string[] DriverNames = {
            "RimMurim.JobDriver_Cultivate",
            "RimMurim.JobDriver_Pyegwan",
            "RimMurim.JobDriver_Chamo"
        };
        private static readonly HashSet<string> Jobs = new HashSet<string>(StringComparer.Ordinal) {
            "RimMurim_Cultivate", "RimMurim_Job_Pyegwan", "RimMurim_Job_Chamo"
        };
        private static readonly ConditionalWeakTable<Pawn_PsychicEntropyTracker, State> States =
            new ConditionalWeakTable<Pawn_PsychicEntropyTracker, State>();
        // Track actual cultivation independently of the psychic tracker (non-psylink mages too).
        private static readonly ConditionalWeakTable<Pawn, State> CultivationStates =
            new ConditionalWeakTable<Pawn, State>();
        private static MethodInfo odysseyPawnGetter;
        private static bool odysseyReadFailed;
        private static readonly FieldInfo IntervalAction = AccessTools.Field(typeof(Toil), "tickIntervalAction");
        private static Action<Pawn_PsychicEntropyTracker> notify;
        private static Action<Pawn_PsychicEntropyTracker, Thing> gain;
        private static Func<Pawn_PsychicEntropyTracker, bool> needs;
        private static bool bridgeFailed;

        private sealed class State
        {
            public Pawn Pawn;
            public Job Job;
            public int LastTick = -1;
            public int Grace;
        }

        static Bridge()
        {
            try
            {
                if (!ModsConfig.RoyaltyActive)
                {
                    Log.Message(Tag + "Royalty inactive; no meditation bridge installed.");
                    return;
                }
                var tracker = typeof(Pawn_PsychicEntropyTracker);
                notify = Bind<Action<Pawn_PsychicEntropyTracker>>(
                    AccessTools.Method(tracker, "Notify_Meditated", Type.EmptyTypes));
                gain = Bind<Action<Pawn_PsychicEntropyTracker, Thing>>(
                    AccessTools.Method(tracker, "GainPsyfocus", new[] { typeof(Thing) }));
                needs = Bind<Func<Pawn_PsychicEntropyTracker, bool>>(
                    AccessTools.PropertyGetter(tracker, "NeedsPsyfocus"));
                if (notify == null)
                {
                    Log.Warning(Tag + "Notify_Meditated unavailable. Original cultivation left untouched.");
                    return;
                }
                if (gain == null || needs == null)
                    Log.Warning(Tag + "Psyfocus gain API unavailable; only meditation notification enabled.");

                var harmony = new Harmony("yj.rimmurim.meditationintegration");
                var postfix = new HarmonyMethod(typeof(Bridge), nameof(WrapToils));
                int count = 0;
                foreach (string name in DriverNames)
                {
                    try
                    {
                        Type driver = AccessTools.TypeByName(name);
                        MethodInfo target = driver == null ? null :
                            AccessTools.DeclaredMethod(driver, "MakeNewToils", Type.EmptyTypes);
                        if (target == null || !typeof(IEnumerable<Toil>).IsAssignableFrom(target.ReturnType))
                        {
                            Log.Warning(Tag + "Skipped missing or incompatible driver: " + name);
                            continue;
                        }
                        harmony.Patch(target, postfix: postfix);
                        count++;
                        Log.Message(Tag + "Patched " + name);
                    }
                    catch (Exception ex)
                    {
                        Log.Warning(Tag + "Driver patch skipped: " + name + " / " + ex.Message);
                    }
                }

                var getter = AccessTools.PropertyGetter(tracker, "IsCurrentlyMeditating");
                if (count > 0 && getter != null && getter.ReturnType == typeof(bool))
                {
                    try
                    {
                        harmony.Patch(getter, postfix: new HarmonyMethod(typeof(Bridge), nameof(MeditationPostfix)));
                    }
                    catch (Exception ex)
                    {
                        Log.Warning(Tag + "Meditation getter patch skipped; notifications remain: " + ex.Message);
                    }
                }
                if (count > 0) InstallOdysseyPatch(harmony);
                Log.Message(Tag + "v0.1.1 initialized; drivers patched: " + count + "/3. " +
                    "Psyfocus API: " + (gain != null && needs != null));
            }
            catch (Exception ex)
            {
                Log.Warning(Tag + "Initialization failed; no job replacement performed: " + ex);
            }
        }

        private static void InstallOdysseyPatch(Harmony harmony)
        {
            try
            {
                Type core = AccessTools.TypeByName("ManaOdyssey.Core.CompManaCore");
                if (core == null)
                {
                    Log.Message(Tag + "Mana Odyssey not installed; optional bridge skipped.");
                    return;
                }
                MethodInfo getter = AccessTools.PropertyGetter(core, "Meditating");
                odysseyPawnGetter = AccessTools.PropertyGetter(core, "Pawn");
                if (getter == null || getter.IsStatic || getter.ReturnType != typeof(bool) ||
                    getter.GetParameters().Length != 0 || odysseyPawnGetter == null ||
                    odysseyPawnGetter.IsStatic || odysseyPawnGetter.GetParameters().Length != 0 ||
                    !typeof(Pawn).IsAssignableFrom(odysseyPawnGetter.ReturnType))
                {
                    Log.Warning(Tag + "Mana Odyssey API changed; optional bridge skipped.");
                    return;
                }
                harmony.Patch(getter, postfix: new HarmonyMethod(typeof(Bridge), nameof(OdysseyMeditationPostfix)));
                Log.Message(Tag + "Mana Odyssey CompManaCore.get_Meditating patched.");
            }
            catch (Exception ex)
            {
                Log.Warning(Tag + "Mana Odyssey optional patch skipped: " + ex.Message);
            }
        }

        public static void OdysseyMeditationPostfix(object __instance, ref bool __result)
        {
            if (__result || odysseyReadFailed || odysseyPawnGetter == null ||
                __instance == null || Find.TickManager == null) return;
            try
            {
                Pawn pawn = odysseyPawnGetter.Invoke(__instance, null) as Pawn;
                if (pawn == null) return;
                State state;
                if (!CultivationStates.TryGetValue(pawn, out state) || !IsActive(pawn, state.Job)) return;
                int age = Find.TickManager.TicksGame - state.LastTick;
                if (age >= 0 && age <= state.Grace) __result = true;
            }
            catch (Exception ex)
            {
                odysseyReadFailed = true;
                Log.Warning(Tag + "Mana Odyssey optional bridge disabled: " + ex.Message);
            }
        }

        private static T Bind<T>(MethodInfo method) where T : class
        {
            if (method == null) return null;
            try { return Delegate.CreateDelegate(typeof(T), method) as T; }
            catch { return null; }
        }

        // Keep every original Toil and callback. Do not replace JobDef or change its timing.
        public static void WrapToils(JobDriver __instance, ref IEnumerable<Toil> __result)
        {
            if (__result != null) __result = Wrap(__instance, __result);
        }

        private static IEnumerable<Toil> Wrap(JobDriver driver, IEnumerable<Toil> original)
        {
            foreach (Toil toil in original)
            {
                if (toil != null)
                {
                    try { AddBridge(driver, toil); }
                    catch (Exception ex) { Log.Warning(Tag + "Toil skipped: " + ex.Message); }
                }
                yield return toil;
            }
        }

        private static void AddBridge(JobDriver driver, Toil toil)
        {
            // Ignore instant and path-arrival toils; only existing sustained work callbacks.
            if (toil.defaultCompleteMode != ToilCompleteMode.Delay &&
                toil.defaultCompleteMode != ToilCompleteMode.Never) return;

            Action originalTick = toil.tickAction;
            Action<int> originalInterval = IntervalAction == null ? null :
                IntervalAction.GetValue(toil) as Action<int>;

            // Use the original per-tick callback when available. Do not wrap both callbacks
            // (the 1.6 interval callback can otherwise double award meditation).
            if (originalTick != null)
            {
                toil.tickAction = () =>
                {
                    Pawn pawn = driver.pawn;
                    Job job = pawn == null ? null : pawn.CurJob;
                    originalTick();
                    Process(pawn, job, 1);
                };
            }
            else if (originalInterval != null)
            {
                Action<int> wrapped = elapsed =>
                {
                    Pawn pawn = driver.pawn;
                    Job job = pawn == null ? null : pawn.CurJob;
                    originalInterval(elapsed);
                    Process(pawn, job, elapsed);
                };
                IntervalAction.SetValue(toil, wrapped);
            }
        }

        private static bool IsActive(Pawn pawn, Job job)
        {
            return pawn != null && job != null && ReferenceEquals(pawn.CurJob, job) &&
                job.def != null && Jobs.Contains(job.def.defName) &&
                pawn.Spawned && !pawn.Dead && !pawn.Downed && !pawn.Drafted &&
                (pawn.pather == null || !pawn.pather.Moving);
        }

        private static void Process(Pawn pawn, Job job, int elapsed)
        {
            if (elapsed <= 0 || !IsActive(pawn, job) || Find.TickManager == null) return;
            int currentTick = Find.TickManager.TicksGame;
            State cultivation = CultivationStates.GetValue(pawn, _ => new State());
            cultivation.Job = job;
            cultivation.LastTick = currentTick;
            cultivation.Grace = Math.Max(2, Math.Min(250, elapsed) + 1);

            // Preserve the tested vanilla/VPE notification and gain path below.
            if (bridgeFailed) return;
            try
            {
                Pawn_PsychicEntropyTracker tracker = pawn.psychicEntropy;
                if (tracker == null || Find.TickManager == null) return;
                State state = States.GetValue(tracker, _ => new State());
                int now = Find.TickManager.TicksGame;
                if (state.LastTick == now && ReferenceEquals(state.Job, job)) return;
                state.Pawn = pawn;
                state.Job = job;
                state.LastTick = now;
                // Preserve short interval-based work status without allowing a different job
                // or a moving pawn to count as meditating.
                state.Grace = Math.Max(2, Math.Min(250, elapsed) + 1);
                notify(tracker); // Also notify magic users without a psylink.
                if (gain != null && needs != null && needs(tracker))
                {
                    int ticks = Math.Min(250, elapsed);
                    for (int i = 0; i < ticks; i++) gain(tracker, null);
                }
            }
            catch (Exception ex)
            {
                // Fail open for RimMurim: a bridge error never interrupts original training.
                bridgeFailed = true;
                Log.Error(Tag + "Bridge disabled for this session after an error: " + ex);
            }
        }

        public static void MeditationPostfix(Pawn_PsychicEntropyTracker __instance, ref bool __result)
        {
            if (__result || bridgeFailed || Find.TickManager == null) return;
            State state;
            if (States.TryGetValue(__instance, out state) && IsActive(state.Pawn, state.Job))
            {
                int age = Find.TickManager.TicksGame - state.LastTick;
                if (age >= 0 && age <= state.Grace) __result = true;
            }
        }
    }
}
