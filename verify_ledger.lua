-- End-to-end test through the integrated probe's real command and mail handlers.
-- Run with texlua verify_ledger.lua or in the packaged Lua 5.1 test runtime.
local frame,now,gold,output={},0,999960,{}
local G={}
local function tick(n) now=now+n frame:OnUpdate(n) end
function frame:SetScript(name,fn) self[name]=fn end
function frame:RegisterEvent() return true end
function frame:UnregisterAllEvents() end
function CreateFrame() return frame end
function GetTime() return now end
function GetServerTime() return 1800000000+math.floor(now) end
function GetBuildInfo() return "1.60.1","71619","",16001 end
function GetMoney() return gold end
local function say(s) output[#output+1]=s end
local log=print
print=say
local inbox={}
function GetInboxNumItems() return #inbox,#inbox end
function GetInboxHeaderInfo(i)
    return nil,nil,"private","private",inbox[i].money,0,20,inbox[i].units,nil,nil,nil,false
end
function GetInboxInvoiceInfo(i)
    local r=inbox[i]
    return r.kind,r.name,"private",r.total,r.n,r.dep,r.fee,0
end
function GetInboxItem(i,slot)
    if slot==1 then return "Linen Cloth",2589,nil,inbox[i].n end
end
C_Item={GetItemNameByID=function() return "Linen Cloth" end}
AuctionHouseFrame={IsShown=function() return true end}
local auction=778442497
C_AuctionHouse={GetNumOwnedAuctions=function() return 1 end,
    GetOwnedAuctionInfo=function() return {auctionID=auction,itemKey={itemID=2589},quantity=2} end}
local function reload()
    G={}
    for _,file in ipairs({"Lot","Mail","Ledger","Probe"}) do
        local path="ui/addon/GoblinQuant"..(file=="Ledger" and "/" or "Probe/")..file..".lua"
        local chunk=assert(loadfile(path))
        chunk("GoblinQuant",G)
    end
end
local function read(rows)
    inbox=rows
    G.probe("mail")
    frame:OnEvent("MAIL_SHOW")
    frame:OnEvent("MAIL_INBOX_UPDATE")
    tick(1.1)
    return GoblinQuantDiagnostics[#GoblinQuantDiagnostics].note or ""
end
local sale={kind="seller",name="Linen Cloth",money=26,total=26,n=2,dep=1,fee=1}
local function post()
    G.probe("clear")
    G.probe("track 2589 2 36")
    assert(read({{kind="buyer",money=0,units=1,total=36,n=2}}):find("Buyer matches"))
    G.probe("post 13 1")
    gold=gold-1
    frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",auction)
    tick(5)
    assert(GoblinQuantTestLot.state=="posted" and GoblinQuantTestLot.verified)
end
local function confirm(id)
    G.ledger("confirm "..tostring(id or auction),say)
    return output[#output]
end
reload()
post()
assert(read({sale,sale}):find("REVIEW"))
assert(read({sale}):find("REVIEW"))
gold=gold+26
read({})
assert(confirm():find("REVIEW") and not GoblinQuantLedger)
post()
assert(read({sale}):find("collect only"))
assert(read({}):find("REVIEW")) -- disappearance without gold
post()
read({sale})
gold=gold+25
assert(read({}):find("REVIEW"))
assert(not GoblinQuantLedger)
post()
read({sale})
tick(181)
gold=gold+26
assert(read({}):find("expired"))
post()
read({sale})
reload()
gold=gold+26
read({})
assert(confirm():find("REVIEW") and not GoblinQuantLedger)
post()
read({sale})
gold=gold+26
read({})
gold=gold+1
assert(confirm():find("REVIEW") and not GoblinQuantLedger)
post()
reload()
assert(read({sale}):find("collect only"))
assert(read({sale}):find("collect only"))
assert(confirm():find("REVIEW"))
gold=gold+26
assert(read({}):find("confirm 778442497"))
assert(confirm(123):find("REVIEW") and not GoblinQuantLedger)
confirm()
local first=GoblinQuantLedger["778442497"]
assert(first.net==-11 and first.payout==26 and first.gross==26 and first.fee==1)
assert(first.cost==36 and first.deposit==1 and not GoblinQuantTestLot)
reload()
assert(confirm():find("Already recorded"))
post()
assert(read({sale}):find("already recorded"))
assert(GoblinQuantLedger["778442497"]==first)
auction=auction+1
post()
read({sale})
gold=gold+26
read({})
confirm()
assert(GoblinQuantLedger[tostring(auction)].sequence==2)
assert(table.concat(output):find("2 confirmed / net -22c",1,true))
assert(not table.concat(output):find("private"))
G.ledger("show 778442497",say)
assert(output[#output]:find("payout 26c"))
-- A failed rescan must invalidate a pending confirmation.
auction=auction+1
post()
read({sale})
gold=gold+26
read({})
G.probe("mail")
G.probe("stop")
assert(confirm():find("REVIEW") and not GoblinQuantLedger[tostring(auction)])
-- A fresh character must not inherit another character's credits.
GoblinQuantLedger,GoblinQuantTestLot=nil,nil
reload()
G.ledger("",say)
assert(output[#output]:find("0 confirmed"))
log("Ledger: duplicate, conflict, reload, collection and independent auction checks passed")
