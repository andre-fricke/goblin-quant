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
local ns={}
for _,file in ipairs({"Lot.lua","Mail.lua","Probe.lua"}) do
    assert(loadfile("ui/addon/GoblinQuantProbe/"..file))("GoblinQuantProbe",ns)
end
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
local inbox,total={},nil
function GetInboxNumItems() return #inbox,total or #inbox end
function GetInboxHeaderInfo(i)
    local m=inbox[i]
    return nil,nil,"private sender",m.subject or "private subject",m.money or 0,
        m.cod or 0,29,m.items and #m.items,nil,nil,nil,m.reply==true,m.gm
end
function GetInboxInvoiceInfo(i)
    return inbox[i].kind,"private item name","private player",100,200,30,10,5
end
function GetInboxItem(i,j)
    local v=inbox[i].items[j]
    if v then return "private",v[1],nil,v[2] end
end
AUCTION_EXPIRED_MAIL_SUBJECT="Expired: %s"
AUCTION_REMOVED_MAIL_SUBJECT="Cancelled: %s"
local function readMail()
    cmd("mail")
    frame:OnEvent("MAIL_SHOW")
    frame:OnEvent("MAIL_INBOX_UPDATE")
    tick(0.5)
    assert(not report().status)
    tick(1)
    return report()
end
assert(readMail().status=="Empty inbox")
cmd("mail")
frame:OnEvent("MAIL_SHOW")
tick(31)
assert(report().shown==nil)
cmd("mail")
frame:OnEvent("MAIL_SHOW")
frame:OnEvent("MAIL_CLOSED")
assert(report().shown==nil)
inbox={{kind="buyer",items={{8170,20},{8170,4}}},{kind="seller",money=1500},
       {kind="seller_temp_invoice"},{subject="Expired: private",items={{8831,5}}},
       {subject="Cancelled: private",items={{8831,4}}},{reply=true,money=555},
       {kind="buyer",cod=10},{gm=true},{subject="Expired: private",reply=true,items={{7,5}}},
       {kind="seller",money=1500}}
total=12
local first=readMail()
assert(first.status=="Partial inbox" and #first.rows==6 and first.skipped==4)
assert(first.rows[1].items[8170]==24 and not first.rows[1].incomplete)
assert(first.rows[2].fields[3]==30 and first.rows[2].money==1500)
assert(first.rows[3].kind=="seller_temp_invoice" and first.rows[4].kind=="possible expiry")
assert(first.rows[5].kind=="possible cancellation" and first.rows[6].money==1500)
total=nil
local again=readMail()
assert(again.status=="Snapshot complete" and #again.rows==6)
cmd("last")
local function checkPrivacy(t)
    for k,v in pairs(t) do
        assert(not tostring(k):find("private") and not tostring(v):find("private"))
        if type(v)=="table" then checkPrivacy(v) end
    end
end
checkPrivacy(GoblinQuantProbeLog)
assert(not table.concat(output):find("private"))
function GetInboxNumItems() error("private") end
assert(readMail().status=="Mailbox read unavailable")
GetInboxNumItems=nil
cmd("mail")
assert(output[#output]:find("Missing GetInboxNumItems"))
log("Mailbox snapshot checks passed")

-- Manually declared test lot, two units. No real trades.
local gold,owned=10000,nil
function GetMoney() return gold end
function GetInboxNumItems() return #inbox,#inbox end
C_Item={GetItemNameByID=function(id) if id==2589 then return "Linen Cloth" end end}
function C_AuctionHouse.GetNumOwnedAuctions() return owned and 1 or 0 end
function C_AuctionHouse.GetOwnedAuctionInfo(i) return owned end
function GetInboxInvoiceInfo(i)
    local v=inbox[i]
    return v.kind,v.name,"private seller",v.gross,v.n,v.dep,v.fee,0
end
local buyer={kind="buyer",items={{2589,2}},gross=36,n=2}
local sale={kind="seller",name="Linen Cloth",gross=40,n=2,dep=1,fee=2,money=39}
local function setup()
    cmd("clear")
    cmd("track 2589 2 36")
    inbox={buyer}
    assert(readMail().note:find("Buyer matches"))
    cmd("post 20 1")
    assert(GoblinQuantProbeLot.state=="watching")
end
local function created()
    gold=gold-1
    frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",123)
    tick(4.1)
end
cmd("track 2589 2 36")
inbox={buyer,buyer}
assert(readMail().note:find("REVIEW"))
assert(GoblinQuantProbeLot.state=="armed")
setup()
owned={auctionID=123,itemKey={itemID=2589},quantity=2}
created()
assert(GoblinQuantProbeLot.verified and GoblinQuantProbeLot.state=="posted")
assert(report().before==nil)
inbox={sale}
local note=readMail().note
assert(note:find("implied fee 2c") and note:find("net change +2c",1,true))
assert(readMail().note==note)
inbox={sale,sale}
assert(readMail().note:find("REVIEW"))
inbox={sale}
sale.name="Other"
assert(readMail().note:find("REVIEW"))
sale.name="Linen Cloth"
sale.money=40
assert(readMail().note:find("REVIEW"))
sale.money=39
inbox={{kind="seller_temp_invoice"}}
assert(readMail().note:find("Pending"))
inbox={{subject="Expired: Linen Cloth",items={{2589,2}}}}
assert(readMail().note:find("possible expiry"))
setup()
owned.itemKey.itemID=8170
created()
assert(GoblinQuantProbeLot.state=="review")
owned=nil
setup()
created()
assert(GoblinQuantProbeLot.verified==nil and report().note:find("unverified"))
inbox={sale}
assert(readMail().note:find("REVIEW: post item unverified"))
setup()
frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",123)
frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",124)
gold=gold-1
tick(5)
assert(GoblinQuantProbeLot.state=="review")
setup()
frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",123)
tick(5)
assert(GoblinQuantProbeLot.state=="review")
setup()
tick(61)
assert(GoblinQuantProbeLot.state=="review")
cmd("clear")
assert(not GoblinQuantProbeLot)
checkPrivacy(GoblinQuantProbeLog)
log("Single-lot correlation checks passed")
