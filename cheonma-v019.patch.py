from pathlib import Path
import sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
p=root/"Source/Main.cs"
s=p.read_text(encoding="utf-8-sig")
def rep(old,new):
    global s
    if s.count(old)!=1:raise RuntimeError("Expected one match: "+old[:120])
    s=s.replace(old,new)
rep('yj.rimmurim.cheonma.v018','yj.rimmurim.cheonma.v019')
rep('0.1.8 Harmony initialization','0.1.9 Harmony initialization')
# The established ExecuteHit prefix is called once per actual melee hit.
# No changes to any hit scheduling, damage, or game RNG.
rep('''                    else if(id!="Olballa"&&id!="Pacheon"&&id!="Balteukma")
                        Fx(victim,"SlashWhite",1.5f);''','''                    else if(id=="Albuta"||id=="Nirabuta")
                        Fx(victim,"BasicStrike019",1.5f);''')
p.write_text(s,encoding="utf-8")
p=root/"RimMurimCheonma/Defs/V019Flecks.xml"
top=ET.Element("Defs")
f=ET.SubElement(top,"FleckDef",ParentName="FleckBase")
for k,v in [("defName","YJ_Cheonma_Fleck_BasicStrike019"),("altitudeLayer","MoteOverhead"),("solidTime","0.12"),("fadeOutTime","0.18")]:
    ET.SubElement(f,k).text=v
g=ET.SubElement(f,"graphicData")
ET.SubElement(g,"texPath").text="Cheonma/V019/BasicStrike"
ET.SubElement(g,"shaderType").text="Mote"
ET.SubElement(g,"drawSize").text="(1,1)"
# Native impactEffecter references are also isolated to the first two forms.
old=ET.parse(root/"RimMurimCheonma/Defs/Effects.xml")
e=next(e for e in old.getroot().findall("EffecterDef") if e.findtext("defName")=="YJ_Cheonma_ImpactWhite")
e.find("defName").text="YJ_Cheonma_ImpactBasic019"
e.find("children/li/fleckDef").text="YJ_Cheonma_Fleck_BasicStrike019"
top.append(e)
ET.indent(top,space="  ");ET.ElementTree(top).write(p,encoding="utf-8",xml_declaration=True)
p=root/"RimMurimCheonma/Defs/Abilities.xml"
t=ET.parse(p)
for a in t.getroot().findall("AbilityDef"):
    if a.findtext("defName") in ("YJ_Cheonma_Ability_Albuta","YJ_Cheonma_Ability_Nirabuta"):
        el=a.find("comps/li[@Class='RimMurim.CompProperties_AbilityMeleeStrike']/impactEffecter")
        assert el is not None
        el.text="YJ_Cheonma_ImpactBasic019"
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
p=root/"RimMurimCheonma/Defs/Projectiles.xml"
t=ET.parse(p)
for a in t.getroot().findall("ThingDef"):
    if a.findtext("defName") in ("YJ_Cheonma_Projectile_Alchatta","YJ_Cheonma_Projectile_Hakhakpa","YJ_Cheonma_Projectile_Hohopa"):
        a.find("graphicData/texPath").text="Cheonma/V019/Projectile"
ET.indent(t,space="  ");t.write(p,encoding="utf-8",xml_declaration=True)
for rel in ["Source/Cheonma.csproj","RimMurimCheonma/About/About.xml"]:
    p=root/rel;p.write_text(p.read_text(encoding="utf-8-sig").replace("0.1.8","0.1.9"),encoding="utf-8")
print("Cheonma v0.1.9: first two per-hit graphics, shared projectile graphic; no gameplay changes")
