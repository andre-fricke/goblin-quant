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
function CreateFrame(kind)
    local f=setmetatable({scripts={}}, {__index=function() return function() end end})
    function f:CreateTexture() return CreateFrame("Texture") end
    function f:SetScript(name,handler) self.scripts[name]=handler end
    function f:SetText(s) self.text=s if s=="Check list" then button=self end end
    function f:GetText() return self.text end
    function f:SetChecked(v) self.checked=v end
    function f:GetChecked() return self.checked end
    function f:CreateFontString()
        local l=CreateFrame("Label")
        table.insert(labels,l)
        return l
    end
    if kind=="Frame" and not panel then panel=f end
    if kind=="EditBox" then input=f end
    if kind=="CheckButton" then confirm=f end
    if kind=="Button" and not button then button=f end
    return f
end
""")
ns = lua.table()
with ZipFile(BytesIO(bridge.archive())) as z:
    for name in z.namelist()[1:]:
        lua.compile(z.read(name))("GoblinQuant",ns)
lua.globals().code = bridge.encode(dict(item=3712,quantity=10,price=300),1800000000000,1800000000000)[0]
lua.globals().batch = bridge.batch([dict(item=6889,quantity=133,price=749,target=1100),
                                    dict(item=3712,quantity=10,price=300,target=500)],
                                   1800000000000,1800000000000)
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
input:SetText(batch)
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
check("85 / 133")
check("6g 20s 50c")
check("Gold limit")
check("43%")
update(6889)
tick(1)
assert(requests==2 and last==3712)
rows=mixed
update(3712)
check("Checked 2 / 2")
check("Remaining 0g 00s 82c")
money=500000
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
check("Timeout")
tick(31)
check("expired")
click()
panel.scripts.OnEvent(panel,"AUCTION_HOUSE_CLOSED")
check("closed")
assert(not confirm:GetChecked())
""")
print("Packaged Lua 5.1 list, budget and price-check tests passed")
