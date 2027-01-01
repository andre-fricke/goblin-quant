"""Offline addon integration test. Requires the optional lupa package with Lua 5.1."""
from io import BytesIO
from zipfile import ZipFile
from lupa.lua51 import LuaRuntime

import bridge

lua = LuaRuntime()
lua.execute("""
now=1800000000
money=62132
function GetMoney() return money end
function GetTime() return now end
C_Item={GetItemNameByID=function(id) return "Test "..id end,GetItemIconByID=function() return 123 end}
function GetServerTime() return now end
function GetBuildInfo() return "1.60.1","71427","",16001 end
function GetCurrentRegion() return 3 end
function UnitFactionGroup() return faction or "Horde" end
SlashCmdList={}
AuctionHouseFrame={IsShown=function() return true end}
requests=0
C_AuctionHouse={
    IsThrottledMessageSystemReady=function() return not busy end,
    SendSearchQuery=function(key) last=key.itemID requests=requests+1 end,
    HasFullCommoditySearchResults=function() return not partial end,
    GetNumCommoditySearchResults=function() return #rows end,
    GetCommoditySearchResultInfo=function(id,i) return rows[i] end
}
labels={}
buttons={}
fields={}
checks={}
function CreateFrame(kind)
    local f=setmetatable({scripts={}}, {__index=function() return function() end end})
    function f:CreateTexture() return CreateFrame("Texture") end
    function f:SetScript(name,handler) self.scripts[name]=handler end
    function f:SetText(s) self.text=s buttons[s]=self if s=="Check list" then button=self end end
    function f:GetText() return self.text end
    function f:SetChecked(v) self.checked=v end
    function f:GetChecked() return self.checked end
    function f:CreateFontString()
        local l=CreateFrame("Label")
        table.insert(labels,l)
        return l
    end
    if kind=="Frame" and not panel then panel=f end
    if kind=="EditBox" then table.insert(fields,f) input=fields[1] end
    if kind=="CheckButton" then table.insert(checks,f) confirm=checks[1] end
    if kind=="Button" and not button then button=f end
    return f
end
""")
ns = lua.table()
with ZipFile(BytesIO(bridge.archive())) as z:
    for name in z.namelist()[1:]:
        lua.compile(z.read(name))("GoblinQuant",ns)
lua.execute("""
local output,previous={},print
print=function(message) output[#output+1]=message end
assert(not SlashCmdList.GOBLINQUANTPROBE)
GoblinQuantProbeLot={state="legacy"}
GoblinQuantProbeLog={{mode="legacy"}}
local gq=SlashCmdList.GOBLINQUANT
gq("ledger")
assert(output[#output]:find("0 confirmed",1,true))
gq("probe lot")
assert(output[#output]:find("No tracked lot.",1,true))
gq("probe track 2589 2 36")
assert(GoblinQuantTestLot.cost==36 and GoblinQuantTestLot.item==2589)
gq("probe clear")
assert(not GoblinQuantTestLot and GoblinQuantProbeLot.state=="legacy")
gq("probe")
assert(output[#output]:find("/gq probe",1,true))
assert(requests==0 and GoblinQuantProbeLog[1].mode=="legacy")
print=previous
""")
lua.globals().code = bridge.encode(dict(item=3712,quantity=10,price=300),1800000000000,1800000000000)[0]
lua.globals().batch = bridge.batch([dict(item=6889,quantity=133,price=749,target=1100),
                                    dict(item=3712,quantity=10,price=300,target=500)],
                                   1800000000000,1800000000000)
lua.globals().plan=bridge.plan_code([
    dict(item=6889,quantity=133,price=749,target=1100,ask=720,risk=0,rate=5000),
    dict(item=3712,quantity=10,price=300,target=500,ask=200,risk=1,rate=0)],
    1800000000000,1800000000000)
from test_ah import PriceCheckTests,T
import exchange
fixture = PriceCheckTests()
fixture.setUp()
bridge.set_source(fixture.path,"adaptive-v3")
lua.globals().v3 = bridge.checks(fixture.path,T)["batch"]
exchange.references(fixture.path,fixture.root,T,"adaptive-v3")
lua.globals().ref = (fixture.root/"References.lua").read_text().split('"')[1]
lua.globals().startTime = T//1000
lua.globals().G = ns
lua.execute("""
assert(G.parse(code,now))
assert(not G.parse(code,now+600))
assert(not G.parse(code,now-1))
assert(not G.parse(code:gsub("3712","3713"),now))
assert(not G.parse(code:gsub("eu","us"),now))
assert(not G.parse(string.rep("1",129),now))
assert(G.list(code,now)[1].item==3712)
assert(not G.list(batch,now+600))
assert(not G.list(batch:gsub("6889","9999"),now))
assert(not G.list(batch:gsub("eu","us"),now))
local deals=G.list(batch,now)
assert(#deals==2 and deals[1].item==6889)
local q=G.evaluate(deals[1],{{quantity=133,unitPrice=730}},true,62132)
assert(q.n==85 and q.cost==62050 and q.profit==26775 and q.roi==43)
local mixed={{quantity=6,unitPrice=300},{quantity=6,unitPrice=200,numOwnerItems=2}}
local a=G.evaluate(deals[2],mixed,true,1500)
assert(a.n==6 and a.cost==1400 and a.count==2)
assert(not G.evaluate(deals[2],mixed,false,1500))
assert(not G.evaluate(deals[2],mixed,true,0))
assert(not G.evaluate(deals[2],{{unitPrice=301,quantity=10}},true,9999))
assert(not G.evaluate(deals[2],{{unitPrice=200,quantity=10,containsOwnerItem=true}},true,9999))
local function check(text)
    for _,l in ipairs(labels) do
        if type(l.text)=="string" and l.text:find(text,1,true) then return end
    end
    error("Missing "..text)
end
local click=button.scripts.OnClick
local function update(id) panel.scripts.OnEvent(panel,"COMMODITY_SEARCH_RESULTS_UPDATED",id) end
local function tick(n) now=now+n panel.scripts.OnUpdate(panel,n) end
assert(not G.list(plan,now+600))
assert(not G.list(plan:gsub("6889","9999"),now))
local test=G.list(plan,now)
assert(test[1].risk==0 and test[1].ask==720 and test[1].rate==5000)
test[1].book={{unitPrice=730,quantity=133}}
test[2].book=mixed
local a=G.allocate(test,62132,G.defaults)
assert(a.reserve==12427 and a.spent==5840+2600)
assert(test[1].quote.n==8 and test[1].quote.hours==2)
assert(test[1].quote.profit==2520 and test[1].quote.roi==43)
assert(not test[2].quote.hours)
assert(G.allocate(test,0,G.defaults).spent==0)
assert(not test[1].quote and not test[2].quote)
assert(G.allocate(test,5000000,G.defaults).spent==97090+2600)
test[1].excluded=true
assert(G.allocate(test,5000000,G.defaults).spent==2600)
test[1].excluded=false
local strict={reserve=0,limit=100,risky=100,roi=50,fee=5}
assert(G.allocate(test,5000000,strict).spent==2600)
strict.fee=50
assert(G.allocate(test,5000000,strict).spent==0)
strict.fee=5
strict.roi=0
local both={{item=1,qty=10,target=200,cap=180,rate=0,risk=1,book={{unitPrice=100,quantity=10}}},
            {item=2,qty=10,target=200,cap=180,rate=10000,risk=0,book={{unitPrice=100,quantity=10}}}}
assert(G.allocate(both,1000,strict).spent==1000)
assert(both[2].quote.n==10 and not both[1].quote)
both[2].book={{unitPrice=170,quantity=6},{unitPrice=100,quantity=4}}
G.allocate(both,1000,strict)
assert(both[2].quote.n==4 and both[1].quote.n==6)
input:SetText(plan)
SlashCmdList.GOBLINQUANT("")
check("Test 6889")
click()
assert(requests==0)
confirm:SetChecked(true)
faction="Alliance"
click()
assert(requests==0)
faction="Horde"
busy=true
click()
assert(requests==0)
busy=false
tick(1)
assert(requests==1 and last==6889)
update(3713)
check("Checking")
rows={{quantity=133,unitPrice=730}}
update(6889)
check("8 / 133")
check("0g 58s 40c")
check("Item cap")
check("43%")
update(6889)
tick(1)
assert(requests==2 and last==3712)
rows=mixed
update(3712)
check("Checked 2 / 2")
check("Allocated 0g 84s 40c")
buttons["100g"].scripts.OnClick()
check("Allocated 9g 96s 90c")
checks[2]:SetChecked(false)
checks[2].scripts.OnClick(checks[2])
check("Allocated 0g 26s 00c")
checks[2]:SetChecked(true)
checks[2].scripts.OnClick(checks[2])
buttons["500g"].scripts.OnClick()
check("133 / 133")
assert(requests==2)
fields[3]:SetText("3")
buttons["Apply"].scripts.OnClick()
check("Risk cap cannot exceed")
buttons["Defaults"].scripts.OnClick()
buttons["Character"].scripts.OnClick()
assert(requests==2)
money=5000000
panel.scripts.OnEvent(panel,"PLAYER_MONEY")
check("gold changed")
click()
rows={{quantity=133,unitPrice=730}}
update(6889)
check("133 / 133")
rows[1].unitPrice=731
update(6889)
check("prices changed")
click()
partial=true
update(6889)
check("Incomplete")
partial=false
tick(1)
tick(13)
check("Retrying")
local beforeRetry=requests
tick(2)
assert(requests==beforeRetry+1)
tick(13)
check("Timeout")
tick(31)
check("expired")
click()
panel.scripts.OnEvent(panel,"AUCTION_HOUSE_CLOSED")
check("closed")
assert(not confirm:GetChecked())
GoblinQuantScans={}
G.referenceStamp=1800000000
G.referenceCode=plan
function GetRealmName() return realm or "PvP" end
function GetRealZoneText() return zone or "Thunder Bluff" end
C_Timer={After=function(_,fn) fn() end}
local function event(key) panel.scripts.OnEvent(panel,"AUCTION_HOUSE_"..key) end
local n=requests
zone="Booty Bay"
SlashCmdList.GOBLINQUANT("auto")
assert(not GoblinQuantAuto and requests==n)
zone=nil
now=1800000601
SlashCmdList.GOBLINQUANT("auto")
assert(requests==n+1)
-- A deferred programmatic edit notification must not cancel the first query.
input.scripts.OnTextChanged(input,false)
assert(confirm:GetChecked(),"Auto check reset by deferred OnTextChanged")
check("Test 6889")
event("SHOW")
assert(requests==n+1)
rows={{quantity=133,unitPrice=730}}
update(6889)
tick(1)
rows=mixed
update(3712)
check("Checked 2 / 2")
assert(#GoblinQuantScans==1)
buttons["100g"].scripts.OnClick()
assert(#GoblinQuantScans==1)
event("CLOSED")
realm="Other"
event("SHOW")
event("CLOSED")
realm=nil
zone="Booty Bay"
event("SHOW")
event("CLOSED")
zone=nil
assert(requests==n+2)
now=1800005400
event("SHOW")
check("Live prices only")
update(6889)
tick(1)
update(3712)
assert(#GoblinQuantScans==2)
check("Allocated 0g 00s 00c")
event("CLOSED")
SlashCmdList.GOBLINQUANT("off")
event("SHOW")
assert(requests==n+4)
event("CLOSED")
realm="  "
function GetRealmID() return rid end
rid=42
SlashCmdList.GOBLINQUANT("auto")
assert(GoblinQuantAuto=="id:42" and requests==n+5)
event("CLOSED")
rid=43
event("SHOW")
assert(requests==n+5)
event("CLOSED")
rid=42
realm="Now visible"
event("SHOW")
assert(requests==n+6)
event("CLOSED")
SlashCmdList.GOBLINQUANT("off")
realm=""
rid=0
SlashCmdList.GOBLINQUANT("auto")
assert(not GoblinQuantAuto and requests==n+6)
function UnitGUID() return guid end
guid="Player-42-ABC123"
SlashCmdList.GOBLINQUANT("auto")
assert(requests==n+7)
event("CLOSED")
guid="Player-43-ABC123"
event("SHOW")
assert(requests==n+7)
event("CLOSED")
guid="Player-42-ABC123"
rid=42
event("SHOW")
assert(requests==n+8)
input.scripts.OnTextChanged(input,false)
assert(confirm:GetChecked())
event("CLOSED")
SlashCmdList.GOBLINQUANT("")
input:SetText("")
input.scripts.OnTextChanged(input,true)
check("Paste a GoblinQuant")
assert(not confirm:GetChecked())
now=startTime+10
input:SetText(v3)
input.scripts.OnTextChanged(input,true)
confirm:SetChecked(true)
buttons["100g"].scripts.OnClick()
click()
assert(last==1)
rows={{quantity=30,unitPrice=1100}}
update(1)
manual=GoblinQuantScans[#GoblinQuantScans]
event("CLOSED")
G.referenceStamp=startTime
G.referenceCode=ref
now=startTime+700
realm="PvP"
SlashCmdList.GOBLINQUANT("auto")
assert(last==1)
rows={{quantity=20,unitPrice=1100,numOwnerItems=13},{quantity=40,unitPrice=1101}}
update(1)
automaticScan=GoblinQuantScans[#GoblinQuantScans]
event("CLOSED")
now=startTime+5400
event("SHOW")
update(1)
expiredScan=GoblinQuantScans[#GoblinQuantScans]
event("CLOSED")
local count=requests
G.referenceStamp=now
G.referenceCode=nil
G.referenceState="emptyV3"
event("SHOW")
check("No new purchases")
event("CLOSED")
G.referenceState="pending"
event("SHOW")
check("Waiting for a V3 decision")
event("CLOSED")
now=now+5400
event("SHOW")
check("Watchlist expired")
assert(count==requests)
""")
print("Packaged Lua 5.1 list, budget and price-check tests passed")

from unittest.mock import patch
from exchange import parse_scan

with patch("exchange.time.time",return_value=1800005500):
    fresh, stale = [parse_scan(lua.globals().GoblinQuantScans[i]) for i in (1,2)]
    assert fresh["modeGold"]==100 and fresh["items"][0]["estimatedProfit"]>0
    assert stale["items"][0]["live"] and not stale["items"][0]["target"]

for line,expected in [(lua.globals().manual,20),(lua.globals().automaticScan,7),
                      (lua.globals().expiredScan,None)]:
    with patch("exchange.time.time",return_value=T//1000+6000):
        scan = parse_scan(line)
    exchange.reconcile(fixture.db,scan)
    assert scan["comparison"]["deals"][0]["matched"]==expected
fixture.doCleanups()
print("Adaptive V3 manual, automatic, owner exclusions and expired reference passed")

# Exercise collection and reload in a fresh VM with the Forever event fixture.
from pathlib import Path
LuaRuntime().execute(Path(__file__).with_name("verify_ledger.lua").read_text())
LuaRuntime().execute(Path(__file__).with_name("verify_positions.lua").read_text())
