from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Expected one match: "+old[:120]+" count="+str(s.count(old)))
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v014','yj.rimmurim.cheonma.v015')
rep('0.1.4 Harmony initialization','0.1.5 Harmony initialization')
# Replace only the prior visual call sites. Keep all gameplay and timing identical.
rep('if(Is(f,"Olballa"))Fx(p,"RingWhite",10f);','if(Is(f,"Olballa"))CheonmaPresentation.AddOlballa(p);')
rep('lastWave[p]=tick;Fx(p,"RingRed",14f);','lastWave[p]=tick; // Maha uses the per-hit visual sequence below.')
rep('''            foreach(var victim in victims)
            {
                if(victim==null||victim.Dead||!victim.Spawned||!IsEnemy(caster,victim))continue;
                CheonmaPresentation.ScheduleCombo''','''            if(!area && victims.Any(v=>v!=null&&!v.Dead&&v.Spawned&&IsEnemy(caster,v)))
                CheonmaPresentation.AddBalteukmaStart(caster);
            foreach(var victim in victims)
            {
                if(victim==null||victim.Dead||!victim.Spawned||!IsEnemy(caster,victim))continue;
                CheonmaPresentation.ScheduleCombo''')
rep('''                    else if(id!="Olballa"&&id!="Pacheon")
                        Fx(victim,id=="Balteukma"?"SlashRed":"SlashWhite",id=="Balteukma"?1.8f:1.5f);''','''                    else if(id!="Olballa"&&id!="Pacheon"&&id!="Balteukma")
                        Fx(victim,"SlashWhite",1.5f);''')
p.write_text(s,encoding="utf-8")
p=root/"Source/CheonmaPresentation.cs"
s=p.read_text(encoding="utf-8")
rep('''            public bool rendered;''','''            public bool rendered;
            public string sprite;
            public float size,angle,life;''')
rep('''            AddCombo(victim);''','''            // New visuals are emitted by each actual scheduled hit, not a separate timer.''')
# Existing independent cast routes and dedup remain unchanged.
rep('''            if(def!=null)
            {
                try{FleckMaker.Static(pos,map,def,14f);}''','''            if(comp==null&&def!=null)
            {
                try{FleckMaker.Static(pos,map,def,14f);}''')
# Emit only the new black horizontal slash, with the proven direct renderer.
a=s.index('                    // Always draw a visible monochrome texture base.')
b=s.index('\n                }\n                else',a)
s=s[:a]+'''                    if(!e.rendered){e.rendered=true;Log.Message("[Cheonma Pacheon FX] rendering v015 texture");}
                    if(riftTexture==null)riftTexture=Make("Cheonma/V015/Pacheon");
                    if(riftTexture==null)riftTexture=Make("Cheonma/KuroKumo/PacheonHorizontal");
                    var pos=e.pos;pos.y=AltitudeLayer.MoteOverhead.AltitudeFor()+.057f;
                    float reveal=Mathf.Lerp(.25f,1f,Mathf.Clamp01(age/.12f));
                    float fade=1f-Mathf.Clamp01((age-.80f)/.44f);
                    Draw(riftTexture,pos,14f*reveal,14f,0,fade);'''+s[b:]
# Capture target position before damage, then select the final image on the last actual hit.
rep('''                h.attempted++;
                try''','''                var fxPos=h.victim.DrawPos;
                h.attempted++;
                try''')
rep('''                if(h.attempted>=30||h.victim.Dead)
                {Finish(h,h.victim.Dead?"dead":"complete");hits.RemoveAt(i);}''','''                bool finalHit=h.attempted>=30||h.victim.Dead;
                EmitHit(map,fxPos,h.form,finalHit);
                if(finalHit)
                {Finish(h,h.victim.Dead?"dead":"complete");hits.RemoveAt(i);}''')
# Add independent generic sprite layer. Use System.Random only for VFX, not Verse.Rand combat state.
idx=s.index('        public override void MapComponentUpdate()')
s=s[:idx]+r'''
        static readonly System.Random fxRandom=new System.Random();
        static readonly Dictionary<string,Material> spriteMats=new Dictionary<string,Material>();
        static readonly string[] mahaPool={"Maha01","Maha02","Maha03","Maha04","Maha05"};
        static readonly string[] hitPool={"Hit01","Hit02","Hit03","Hit04","Hit05","Hit06","Hit07"};
        static Material SpriteMat(string name)
        {
            if(spriteMats.TryGetValue(name,out var mat))return mat;
            mat=Make("Cheonma/V015/"+name);
            if(mat==null)Log.WarningOnce("[Cheonma FX] Missing sprite "+name,19821500+name.GetHashCode());
            spriteMats[name]=mat;return mat;
        }
        static void Emit(Map map,Vector3 pos,string name,float size,float angle,float life)
        {
            try
            {
                var c=map?.GetComponent<CheonmaPresentation>();
                if(c==null)return;
                c.entries.Add(new Entry{pos=pos,start=Time.realtimeSinceStartup,sprite=name,size=size,angle=angle,life=life});
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma FX] "+ex,19821501);}
        }
        public static void AddBalteukmaStart(Pawn p)
        {if(p?.Map!=null)Emit(p.Map,p.DrawPos,"Start",4.5f,0f,.34f);}
        public static void AddOlballa(Pawn p)
        {if(p?.Map!=null)Emit(p.Map,p.DrawPos,"Olballa",10f,0f,.60f);}
        static void EmitHit(Map map,Vector3 pos,string form,bool final)
        {
            try
            {
                bool maha=form=="YJ_Cheonma_Ability_Mahabalteukma";
                if(final){Emit(map,pos,"Lotus",maha?5.0f:3.6f,0f,.60f);return;}
                var pool=maha?mahaPool:hitPool;
                Emit(map,pos,pool[fxRandom.Next(pool.Length)],maha?4.2f:3.2f,(float)fxRandom.NextDouble()*360f,.13f);
            }
            catch(Exception ex){Log.WarningOnce("[Cheonma FX] hit sprite "+ex,19821502);}
        }
'''+s[idx:]
rep('''                if(age>=1.5f){entries.RemoveAt(j);continue;}
                if(e.rift)''','''                if(e.sprite!=null)
                {
                    if(age>=e.life){entries.RemoveAt(j);continue;}
                    var pos=e.pos;pos.y=AltitudeLayer.MoteOverhead.AltitudeFor()+.06f+(j%20)*.0003f;
                    float t=Mathf.Clamp01(age/e.life);
                    float alpha=1f-Mathf.Clamp01((t-.40f)/.60f);
                    float scale=e.size*Mathf.Lerp(.87f,1.05f,Mathf.Clamp01(t*3f));
                    float spin=e.sprite.StartsWith("Maha")||e.sprite=="Start"||e.sprite=="Olballa"?t*35f:0f;
                    Draw(SpriteMat(e.sprite),pos,scale,scale,e.angle+spin,alpha);
                    continue;
                }
                if(age>=1.5f){entries.RemoveAt(j);continue;}
                if(e.rift)''')
p.write_text(s,encoding="utf-8")
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.4","0.1.5"),encoding="utf-8")
print("Cheonma 0.1.5 visual-only patch")
