-- Simulate only the observed Forever mail and AH shapes plus mocked bag/tooltip APIs.
local G,buttons,frames,items,inbox,amount,clock={},{},{},{},{},999986,1800000000
local names={[13755]="Squid",[2589]="Linen"}
local function noop() end
function CreateFrame(kind)
    local f=setmetatable({visible=true},{__index=function() return noop end})
    frames[#frames+1]=f
    function f:SetScript(k,v) self[k]=v end
    function f:Show() self.visible=true end
    function f:Hide() self.visible=false end
    function f:IsShown() return self.visible end
    function f:CreateFontString() return CreateFrame("Text") end
    function f:SetText(s) self.text=s end
    if kind=="Button" then buttons[#buttons+1]=f end
    return f
end
local function click(s)
    for _,b in ipairs(buttons) do if b.visible and b.text==s then b:OnClick() return end end
    error("No "..s)
end
local function shown(s)
    for _,b in ipairs(frames) do
        if b.visible and type(b.text)=="string" and b.text:find(s,1,true) then return true end
    end
end
GetTime=function() return clock end
GetServerTime=GetTime
GetMoney=function() return amount end
date=os.date
G.tradeGold=tostring
G.tradeCount=noop
G.tradeMarket=function() return true end
C_Item={GetItemNameByID=function(i) return names[i] end,GetItemCount=function(i) return items[i] or 0 end}
function GetInboxNumItems() return #inbox,#inbox end
function GetInboxHeaderInfo(i)
    return nil,nil,"private","private",inbox[i].money,0,20,inbox[i].units,nil,nil,nil,false
end
function GetInboxInvoiceInfo(i)
    local r=inbox[i]
    return r.kind,names[r.id],"private",r.total,r.n,r.dep,r.fee,0
end
function GetInboxItem(i,slot)
    if slot==1 then return names[inbox[i].id],inbox[i].id,nil,inbox[i].n end
end
local price,auction,partial,owner=59,nil,false,0
C_AuctionHouse={
    HasFullCommoditySearchResults=function() return not partial end,
    GetNumCommoditySearchResults=function() return 1 end,
    GetCommoditySearchResultInfo=function() return {unitPrice=price,quantity=10,numOwnerItems=owner} end,
    GetNumOwnedAuctions=function() return 1 end,
    GetOwnedAuctionInfo=function() return auction end}
local tip
GameTooltip={HookScript=function(_,_,cb) tip=cb end,GetItem=function() return "Squid","item:13755" end,
    AddLine=function(_,s) GameTooltip.last=s end}
local events
local function loadModules()
    buttons,frames={},{}
    for _,file in ipairs({"Lot","Mail","Ledger","Positions"}) do
        local path="ui/addon/GoblinQuant"..((file=="Lot" or file=="Mail") and "Probe/" or "/")..file..".lua"
        assert(loadfile(path))("GoblinQuant",G)
    end
    events=frames[#frames]
    events:OnEvent("PLAYER_LOGIN")
end
local function tick(dt) clock=clock+(dt or 1) events:OnUpdate(dt or 1) end
local function fire(e,id) events:OnEvent(e,id) end
local function trade(id,n,cost,target)
    local top=cost/n
    return {item=id,at=clock,expires=clock+70,cap=top,target=target,
        book={{numOwnerItems=0}},quote={n=n,cost=cost,top=top}}
end
local settings={fee=5,roi=20}
local function buy(d)
    assert(G.trackPosition(d,settings))
    amount=amount-d.quote.cost
    fire("PLAYER_MONEY")
    assert(G.position(d.item).state=="paid")
    return {kind="buyer",money=0,id=d.item,n=d.quote.n,total=d.quote.cost,units=1}
end
local function refresh() fire("MAIL_INBOX_UPDATE") tick() end
local function pickup(index)
    click("Select")
    local row=table.remove(inbox,index)
    items[row.id]=row.n
    refresh()
    assert(G.position(row.id).state=="held")
end
local function list(id,n,unit,deposit,number)
    price=unit+1
    fire("COMMODITY_SEARCH_RESULTS_UPDATED",id) tick()
    click("Watch")
    auction={auctionID=number,quantity=n,unitPrice=unit,itemKey={itemID=id}}
    amount=amount-deposit
    items[id]=0
    fire("PLAYER_MONEY")
    fire("AUCTION_HOUSE_AUCTION_CREATED",number)
    tick(4)
    assert(G.position(id).state=="posted")
end
local function collect(row)
    inbox={row}
    fire("MAIL_SHOW") refresh()
    click("Select")
    amount=amount+row.money
    fire("PLAYER_MONEY")
    inbox={}
    refresh()
    assert(not (GoblinQuantLedger or {})[tostring(G.position(row.id).auction)])
    click("Confirm")
    fire("MAIL_CLOSED")
end
loadModules()
local a,b=13755,2589
items[a]=1
assert(not G.trackPosition(trade(a,6,240,58),settings))
items[a]=0
local d=trade(a,6,240,58)
tick(31)
assert(not G.trackPosition(d,settings))
local squid=buy(trade(a,6,240,58))
assert(not G.trackPosition(trade(a,6,240,58),settings))
-- The earlier Linen loss is an accounting fixture, never a purchase recommendation.
assert(not G.trackPosition(trade(b,2,36,13),settings))
local cloth=buy(trade(b,2,36,25))
inbox={squid,squid}
fire("MAIL_SHOW") refresh()
assert(not shown("Select"))
inbox={squid,cloth}
refresh()
pickup(2)
pickup(1)
fire("MAIL_CLOSED")
fire("AUCTION_HOUSE_SHOW")
price=54
fire("COMMODITY_SEARCH_RESULTS_UPDATED",a) tick()
tip(GameTooltip)
assert(GameTooltip.last:find("HOLD") and shown("HOLD"))
price=59
partial=true
fire("COMMODITY_SEARCH_RESULTS_UPDATED",a) tick()
assert(not shown("Watch"))
partial=false
owner=1
fire("COMMODITY_SEARCH_RESULTS_UPDATED",a) tick()
assert(not shown("Watch"))
owner=0
fire("COMMODITY_SEARCH_RESULTS_UPDATED",a) tick()
tip(GameTooltip)
assert(GameTooltip.last:find("LIST NOW") and shown("Watch"))
tick(31)
assert(not shown("Watch"))
list(a,6,58,2,885803219)
loadModules()
local sale={kind="seller",money=332,id=a,n=6,total=348,dep=1,fee=17}
inbox={sale,sale}
fire("MAIL_SHOW") refresh()
assert(not shown("Select"))
inbox={{kind="seller",money=331,id=a,n=6,total=348,dep=1,fee=17}}
refresh()
assert(not shown("Select"))
collect(sale)
local entry=GoblinQuantLedger["885803219"]
assert(entry.net==90 and entry.fee==17 and entry.refund==1 and entry.deposit==2)
assert(not G.position(a) and G.position(b).state=="held")
G.ledger("confirm 885803219",print)
assert(not next(GoblinQuantLedger,"885803219"))
-- Replay the actual losing post, ignoring the recommended price, as a historic accounting input.
G.position(b).unit=13
fire("AUCTION_HOUSE_SHOW")
list(b,2,13,1,778442497)
collect({kind="seller",money=26,id=b,n=2,total=26,dep=1,fee=1})
assert(GoblinQuantLedger["778442497"].net==-11 and amount==999986+79)
loadModules()
assert(GoblinQuantLedger["885803219"].net==90)
local x=buy(trade(a,6,240,58))
inbox={x}
fire("MAIL_SHOW") refresh()
click("Select")
tick(181)
assert(G.position(a).state=="review")
print("Positions: two lots, receipts, timer, bag stock, tooltip, reload, stale quotes, +90c and -11c passed")
GoblinQuantPositions={}
inbox={}
fire("MAIL_CLOSED")
local y=buy(trade(a,6,240,58))
inbox={y}
fire("MAIL_SHOW") refresh()
click("Select")
loadModules()
assert(G.position(a).state=="review")
GoblinQuantPositions={}
assert(G.trackPosition(trade(a,6,240,58),settings))
amount=amount-239
fire("PLAYER_MONEY")
assert(G.position(a).state=="review")
GoblinQuantPositions={}
inbox={buy(trade(a,6,240,58))}
fire("MAIL_SHOW") refresh()
pickup(1)
items[a]=7
tick()
assert(G.position(a).state=="review")
print("Interrupted collection, changed cost and mixed private stock blocked")
