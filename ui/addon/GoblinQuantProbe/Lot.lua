-- One manually identified commodity lot. Never book from a snapshot.
local addon,G=...
local lotKey=addon=="GoblinQuant" and "GoblinQuantTestLot" or "GoblinQuantProbeLot"
local function valid(n)
    return type(n)=="number" and n>=0 and n<=9007199254740991 and n==math.floor(n)
end
local function itemName(id)
    if C_Item and type(C_Item.GetItemNameByID)=="function" then
        local ok,name=pcall(C_Item.GetItemNameByID,id)
        if ok and type(name)=="string" and name~="" then return name end
    end
end
function G.invoiceMatches(value)
    local lot=_G[lotKey]
    if not lot then return end
    local expected=itemName(lot.item) or lot.name
    if expected and type(value)=="string" and value~="" then return expected==value end
end
local function exact(row,item,n)
    return not row.incomplete and row.items[item]==n and next(row.items)==item
        and not next(row.items,item)
end
function G.describe(lot)
    return ("#%d x%d / paid %dc / %s"):format(lot.item,lot.n,lot.cost,lot.state)
end
function G.compare(run,position)
    local lot=position or _G[lotKey]
    if not lot then return end
    if run.total==0 then return "No evidence. Lot unchanged." end
    if run.total~=1 or run.shown~=1 or #run.rows~=1 then
        return "REVIEW: require a single visible AH message and no other mail."
    end
    local row=run.rows[1]
    local f=row.fields
    if row.kind=="buyer" and (lot.state=="armed" or lot.state=="buyer") then
        if not exact(row,lot.item,lot.n) or row.money~=0 or f[1]~=lot.cost or f[2]~=lot.n then
            return "REVIEW: buyer fields differ from declared total, item or count."
        end
        lot.name=itemName(lot.item) or lot.name
        lot.state="buyer"
        lot.buyerVerified=true
        return "Buyer matches declared lot. "..G.describe(lot)
    end
    if lot.state~="posted" then return "REVIEW: no single observed post." end
    if row.kind=="possible expiry" or row.kind=="possible cancellation" then
        if exact(row,lot.item,lot.n) then
            return "REVIEW: "..row.kind.." matches item and count. Verify return manually."
        end
        return "REVIEW: return differs from lot."
    end
    if row.kind=="seller_temp_invoice" then return "Pending invoice. Wait for payout." end
    if row.kind~="seller" or not row.nameMatch or next(row.items) or row.incomplete then
        return "REVIEW: seller item name missing or mismatched, or unexpected attachment."
    end
    local gross=lot.unit*lot.n
    -- A full sale can return less than the observed posting debit (build 71619).
    -- The invoice independently explains the attachment, never the original debit.
    local refund,fee=f[3],f[4]
    if f[1]~=gross or f[2]~=lot.n or not valid(lot.deposit) or lot.spent~=lot.deposit
        or not valid(refund) or refund>lot.deposit or not valid(row.money) or row.money==0 then
        return "REVIEW: check invoice total, quantity, deposit and attached money."
    end
    if not valid(fee) or fee>gross or row.money~=gross-fee+refund then
        return "REVIEW: cash movement or raw invoice fields disagree."
    end
    local prefix=lot.verified and "" or "REVIEW: post item unverified. "
    return prefix..("Candidate #%d x%d / gross %dc / deposit paid %dc, returned %dc, lost %dc / implied fee %dc / payout %dc / net change %+dc. Verify before collection."):format(
        lot.item,lot.n,gross,lot.spent,refund,lot.spent-refund,fee,row.money,
        row.money-lot.cost-lot.spent),lot.verified and row or nil
end
local function owned(lot)
    local ah=C_AuctionHouse
    local n=ah.GetNumOwnedAuctions()
    if not valid(n) or n>10000 then return end
    for i=1,n do
        local a=ah.GetOwnedAuctionInfo(i)
        if a and a.auctionID==lot.auction then
            if not a.itemKey or not a.itemKey.itemID or not a.quantity then return end
            return a.itemKey.itemID==lot.item and a.quantity==lot.n
        end
    end
end
function G.checkOwned(lot)
    if lot.auction and lot.verified==nil then
        local ok,value=pcall(owned,lot)
        if ok then lot.verified=value end
    end
end
function G.postResult(run,before)
    local lot=_G[lotKey]
    if not lot or lot.state~="watching" then return end
    local ok,gold=pcall(GetMoney)
    if ok and valid(gold) then lot.spent=before-gold end
    G.checkOwned(lot)
    lot.state="review"
    if run.status=="observed" and run.created==1 and lot.auction and lot.verified~=false
        and lot.spent==lot.deposit then lot.state="posted" end
    local check="unverified"
    if lot.verified==true then check="confirmed" elseif lot.verified==false then check="mismatch" end
    run.note=G.describe(lot).." / created "..run.created.." / auction "..tostring(lot.auction or "?")
        .." / item "..check.." / gold out "..tostring(lot.spent or "?").."c"
end
function G.arm(msg,say)
    if _G[lotKey] then say("Lot exists. Use /gqprobe lot or /gqprobe clear.") return end
    local id,n,cost=msg:match("^track (%d+) (%d+) (%d+)$")
    id,n,cost=tonumber(id),tonumber(n),tonumber(cost)
    if not id or id<1 or id>2147483647 or n<1 or n>100000 or cost<1 or cost>5000000 then
        say("Usage: /gqprobe track ITEM_ID COUNT TOTAL_COPPER") return
    end
    _G[lotKey]={item=id,n=n,cost=cost,state="armed",name=itemName(id)}
    say(G.describe(_G[lotKey])..". Use /gqprobe mail before opening.")
end
