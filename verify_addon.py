"""Offline addon integration test. Requires the optional lupa package with Lua 5.1."""
from io import BytesIO
from zipfile import ZipFile
from lupa.lua51 import LuaRuntime

import bridge

lua = LuaRuntime()
lua.execute("""
now=1800000000
function GetServerTime() return now end
function GetBuildInfo() return "1.60.1","71427","",16001 end
function GetCurrentRegion() return 3 end
function UnitFactionGroup() return faction or "Horde" end
SlashCmdList={}
AuctionHouseFrame={IsShown=function() return true end}
requests=0
C_AuctionHouse={
    IsThrottledMessageSystemReady=function() return not busy end,
    SendSearchQuery=function(key) assert(key.itemID==3712) requests=requests+1 end,
    HasFullCommoditySearchResults=function() return not partial end,
    GetNumCommoditySearchResults=function() return #rows end,
    GetCommoditySearchResultInfo=function(id,i) return rows[i] end
}
labels={}
function CreateFrame(kind)
    local f=setmetatable({scripts={}}, {__index=function() return function() end end})
    function f:SetScript(name,handler) self.scripts[name]=handler end
    function f:SetText(s) self.text=s end
    function f:GetText() return self.text end
    function f:SetChecked(v) self.checked=v end
    function f:GetChecked() return self.checked end
    function f:CreateFontString()
        local l=CreateFrame("Label")
        table.insert(labels,l)
        return l
    end
    if kind=="Frame" then panel=f end
    if kind=="EditBox" then input=f end
    if kind=="CheckButton" then confirm=f end
    if kind=="Button" then button=f end
    return f
end
""")
ns = lua.table()
with ZipFile(BytesIO(bridge.archive())) as z:
    for name in z.namelist()[1:]:
        lua.compile(z.read(name))("GoblinQuant",ns)
lua.globals().code = bridge.encode(dict(item=3712,quantity=10,price=300),1800000000000,1800000000000)[0]
lua.globals().G = ns
lua.execute("""
assert(G.parse(code,now))
assert(not G.parse(code,now+600))
assert(not G.parse(code,now-1))
assert(not G.parse(code:gsub("3712","3713"),now))
assert(not G.parse(code:gsub("eu","us"),now))
assert(not G.parse(string.rep("1",129),now))
local function check(text)
    assert(labels[5].text:find(text,1,true),labels[5].text)
end
local click=button.scripts.OnClick
local function update(id) panel.scripts.OnEvent(panel,"COMMODITY_SEARCH_RESULTS_UPDATED",id or 3712) end
input:SetText(code)
SlashCmdList.GOBLINQUANT("")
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
click()
assert(requests==1)
update(3713)
check("Waiting")
rows={{quantity=6,unitPrice=300},{quantity=6,unitPrice=200,numOwnerItems=2}}
update()
check("Within limit")
check("0g 26s 00c")
rows[1].unitPrice=299
update()
check("changed")
click()
rows[1].unitPrice=301
update()
check("Above limit")
click()
partial=true
update()
check("Incomplete")
partial=false
click()
rows[1].containsOwnerItem=true
update()
check("Insufficient")
click()
now=now+13
panel.scripts.OnUpdate()
check("expired")
click()
panel.scripts.OnEvent(panel,"AUCTION_HOUSE_CLOSED")
check("closed")
assert(not confirm:GetChecked())
""")
print("Packaged Lua 5.1 price-check tests passed")
