-- Run from repository root with texlua verify_probe.lua
local now,open,ready,full,rows,last,requests=0,true,true,true,{},nil,0
local frame, output = {}, {}
function frame:SetScript(name,handler) self[name]=handler end
function frame:RegisterEvent(name) self[name]=true end
function frame:RegisterAllEvents() self.all=true end
function frame:UnregisterAllEvents() self.all=false end
function CreateFrame() return frame end
function GetTime() return now end
function GetServerTime() return 1800000000+math.floor(now) end
function GetBuildInfo() return "1.60.1","71542","",16001 end
function GetRealZoneText() return "Orgrimmar" end
function GetCurrentRegion() return 3 end
function UnitFactionGroup() return "Horde" end
AuctionHouseFrame={IsShown=function() return open end}
SlashCmdList={}
C_AuctionHouse={
    IsThrottledMessageSystemReady=function() return ready end,
    HasFullCommoditySearchResults=function() return full end,
    GetNumCommoditySearchResults=function() return #rows end,
    GetCommoditySearchResultInfo=function(_,i) return rows[i] end,
    SendSearchQuery=function(key) requests=requests+1 last=key.itemID end
}
local log=print
print=function(s) output[#output+1]=s end
dofile("ui/addon/GoblinQuantProbe/Probe.lua")
local cmd=SlashCmdList.GOBLINQUANTPROBE
local function tick(dt) now=now+dt frame:OnUpdate(dt) end
local function event(id) frame:OnEvent("COMMODITY_SEARCH_RESULTS_UPDATED",id) end
local function report() return GoblinQuantProbeLog[#GoblinQuantProbeLog] end
open=false
cmd("scan")
open=true
cmd("scan 1 1")
cmd("scan 1 2 3 4 5 6")
cmd("scan nope")
assert(not GoblinQuantProbeLog)
ready=false
cmd("scan")
tick(1)
assert(requests==0)
ready=true
tick(1)
assert(last==8170)
event(99)
full=false
event(last)
assert(#report().rows==0)
rows={{unitPrice=20,quantity=10,numOwnerItems=3},{unitPrice=25,quantity=4,containsOwnerItem=true},
      {unitPrice=30,quantity=2},{unitPrice=35,quantity=3,containsOwnerItem=false}}
full=true
event(last)
event(last)
local a=report().rows[1]
assert(a.levels==4 and a.own==3 and a.unknown==6)
tick(0.5)
assert(requests==1)
tick(0.6)
assert(last==8831)
full=false
event(last)
tick(13)
tick(1)
assert(last==13755)
tick(13)
assert(report().rows[2].state=="incomplete" and report().rows[3].state=="timeout")
assert(report().status=="finished" and requests==3)
full=true
cmd("scan 42 43")
tick(1)
rows={{quantity=-1,unitPrice=3}}
event(last)
assert(report().rows[1].state=="invalid")
tick(1)
rows={}
event(last)
assert(report().rows[2].levels==0 and report().status=="finished")
cmd("scan")
tick(1)
frame:OnEvent("AUCTION_HOUSE_CLOSED")
assert(report().status=="AH closed")
cmd("scan")
cmd("stop")
tick(30)
assert(requests==6 and report().status=="stopped")
cmd("events")
assert(frame.all)
frame:OnEvent("CHAT_MSG_SAY","private")
frame:OnEvent("MAIL_SHOW")
frame:OnEvent("MAIL_INBOX_UPDATE",123,"private",{})
assert(report().events["MAIL_SHOW()"]==1)
assert(report().events["MAIL_INBOX_UPDATE(number,string,table)"]==1 and report().keys==2)
tick(61)
assert(not frame.all and report().status=="finished")
cmd("last")
assert(not table.concat(output):find("private"))
for i=1,10 do cmd("scan") cmd("stop") end
assert(#GoblinQuantProbeLog==8)
log("Probe offline checks passed")
