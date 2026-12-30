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

-- Forever 71619: one seller receipt for all six units, multiple buyers.
-- The old comparison returned REVIEW without persisting a block on this lot.
local fish="Raw Winter Squid"
auction=885803219
C_Item.GetItemNameByID=function() return fish end
function GetInboxItem(i,slot)
    if slot==1 then return fish,13755,nil,inbox[i].n end
end
C_AuctionHouse.GetOwnedAuctionInfo=function()
    return {auctionID=auction,itemKey={itemID=13755},quantity=6}
end
gold=999746
G.probe("track 13755 6 240")
assert(read({{kind="buyer",money=0,units=1,total=240,n=6}}):find("Buyer matches"))
G.probe("post 58 2")
gold=gold-2
frame:OnEvent("AUCTION_HOUSE_AUCTION_CREATED",auction)
tick(5)
assert(GoblinQuantTestLot.state=="posted" and GoblinQuantTestLot.spent==2)
reload()
local function receipt(refund,fee,payout)
    return {kind="seller",name=fish,money=payout,total=348,n=6,dep=refund,fee=fee}
end
local fishSale=receipt(1,17,332)
for _,bad in ipairs({receipt(nil,17,331),receipt(3,17,334),receipt(1,17,333),
                     receipt(1,nil,332),receipt(1,18,332),receipt(-1,17,330)}) do
    assert(read({bad}):find("REVIEW"))
    assert(confirm():find("REVIEW") and not GoblinQuantLedger)
end
local partial=receipt(1,17,332)
partial.n=5
assert(read({partial}):find("REVIEW"))
local saved={}
for k,v in pairs(GoblinQuantTestLot) do saved[k]=v end
assert(read({receipt(0,17,331)}):find("returned 0c, lost 2c"))
assert(read({receipt(1,18,331)}):find("conflicting observations"))
assert(GoblinQuantTestLot.blocked and not GoblinQuantLedger)
-- Restore the unblocked posted state for the real, previously uncollected invoice.
GoblinQuantTestLot=saved
reload()
local note=read({fishSale})
assert(note:find("collect only") and note:find("deposit paid 2c, returned 1c, lost 1c"))
assert(note:find("net change +90c",1,true) and not GoblinQuantLedger)
assert(read({fishSale})==note)
assert(confirm():find("REVIEW"))
gold=gold+332
assert(gold==1000076 and read({}):find("confirm 885803219"))
confirm()
local entry=GoblinQuantLedger["885803219"]
assert(entry.gross==348 and entry.deposit==2 and entry.refund==1 and entry.fee==17)
assert(entry.payout==332 and entry.net==90 and not GoblinQuantTestLot)
reload()
assert(confirm():find("Already recorded"))
G.ledger("",say)
assert(output[#output-1]:find("1 confirmed / net +90c",1,true))
assert(output[#output]:find("deposit paid 2c, returned 1c, lost 1c"))
first.refund=nil
GoblinQuantLedger[first.id]=first
G.ledger("show 778442497",say)
assert(output[#output]:find("deposit paid 1c, returned 1c, lost 0c"))
log("Ledger: 71619 payout 332c, refund 1c of 2c, net +90c, old entries and invalid invoices passed")
