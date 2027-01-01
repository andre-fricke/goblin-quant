-- Per-character manual trade journal. Only the player can commit a payment.
local _,G=...
local pending -- A reload invalidates the short, in-memory collection window.
local function copper(n)
    return type(n)=="number" and n>=0 and n<=9007199254740991 and n==math.floor(n)
end
local function wallet()
    local ok,n=pcall(GetMoney)
    if ok and copper(n) then return n end
end
local function key(lot)
    if lot and copper(lot.auction) and lot.auction>0 then
        return ("%.0f"):format(lot.auction)
    end
end
local function entries()
    return GoblinQuantLedger or {}
end
local function reject(lot,reason)
    pending=nil
    lot.blocked=reason
    return "REVIEW: "..reason..". No credit."
end
local function eligible(lot)
    return lot and lot.state=="posted" and lot.verified==true and not lot.blocked
       and key(lot) and lot.spent==lot.deposit and copper(lot.cost) and lot.cost>0
       and copper(lot.deposit) and copper(lot.n) and lot.n>0
       and copper(lot.unit) and lot.unit>0 and lot.buyerVerified==true
end
local function validWindow(lot)
    return pending and pending.lot==lot and pending.id==key(lot)
       and GetTime()>=pending.started and GetTime()-pending.started<=180
end

-- The caller has already checked item, count, invoice, deposit and fee.
function G.ledgerSnapshot(run,candidate)
    local lot=GoblinQuantTestLot
    if not lot or lot.state~="posted" then pending=nil return end
    if lot.blocked then return "REVIEW: "..lot.blocked end
    if entries()[key(lot)] then return reject(lot,"auction already recorded") end
    if not eligible(lot) then return "REVIEW: purchase or posting unverified" end
    local sellers=0
    for _,row in ipairs(run.rows) do
        if row.kind=="seller" then sellers=sellers+1 end
    end
    if run.shown~=run.total then return reject(lot,"incomplete mailbox") end
    if sellers>1 then return reject(lot,"multiple sale receipts") end
    if run.total==0 and run.shown==0 and #run.rows==0 then
        if not pending then return end
        if not validWindow(lot) then return reject(lot,"collection window expired") end
        local after=wallet()
        if not after or after-pending.before~=pending.amount then
            return reject(lot,"wallet change does not match payout")
        end
        pending.after=after
        return "Verify this collection, then /gq ledger confirm "..pending.id
    end
    if not candidate or run.total~=1 or run.shown~=1 or sellers~=1 then
        if pending then return reject(lot,"inbox changed during collection") end
        return
    end
    local money=wallet()
    if not money then return reject(lot,"wallet unavailable") end
    if pending and (not validWindow(lot) or pending.after or money~=pending.before
            or pending.amount~=candidate.money or pending.refund~=candidate.fields[3]
            or pending.fee~=candidate.fields[4]) then
        return reject(lot,"conflicting observations")
    end
    pending=pending or {lot=lot,id=key(lot),started=GetTime(),before=money,
                        amount=candidate.money,refund=candidate.fields[3],fee=candidate.fields[4]}
    return "If correct, collect only this payout. Close and rescan with /gq probe mail within 3 min."
end

function G.ledgerReset()
    pending=nil
end
local function detail(entry,say)
    if not entry then say("No entry for this auction.") return end
    -- Prior versions only accepted exact deposit returns.
    local refund=entry.refund or entry.deposit
    say(("Auction %s / #%d x%d / paid %dc / gross %dc / deposit paid %dc, returned %dc, lost %dc / fee %dc / payout %dc / net %+dc"):format(
        entry.id,entry.item,entry.n,entry.cost,entry.gross,entry.deposit,refund,entry.deposit-refund,entry.fee,entry.payout,entry.net))
end
local function show(say)
    local count,net,last=0,0,nil
    for _,entry in pairs(entries()) do
        count=count+1
        net=net+entry.net
        if not last or entry.sequence>last.sequence then last=entry end
    end
    say(("Ledger: %d confirmed / net %+dc"):format(count,net))
    if last then detail(last,say) end
    local lot=GoblinQuantTestLot
    if lot then say(G.describe(lot)..(lot.blocked and " / REVIEW: "..lot.blocked or "")) end
    if validWindow(lot) and pending.after then say("Verify, then /gq ledger confirm "..pending.id) end
end
local function commit(lot,receipt,say)
    local id=key(lot)
    if not eligible(lot) or entries()[id] or receipt.id~=id then return false end
    local gross=lot.unit*lot.n
    if wallet()~=receipt.after or receipt.after-receipt.before~=receipt.amount
        or not copper(receipt.refund) or receipt.refund>lot.spent
        or not copper(receipt.fee) or receipt.fee>gross
        or receipt.amount~=gross-receipt.fee+receipt.refund then
        say("REVIEW: cash discrepancy") return false
    end
    local sequence=1
    for _ in pairs(entries()) do sequence=sequence+1 end
    if type(GetServerTime)~="function" then say("REVIEW: missing server clock.") return end
    local stamp=GetServerTime()
    if not copper(stamp) or stamp==0 then say("REVIEW: invalid server time.") return end
    local entry={id=id,sequence=sequence,item=lot.item,n=lot.n,cost=lot.cost,
        gross=gross,deposit=lot.spent,refund=receipt.refund,fee=receipt.fee,payout=receipt.amount,
        net=receipt.amount-lot.spent-lot.cost,confirmed=stamp}
    GoblinQuantLedger=GoblinQuantLedger or {}
    GoblinQuantLedger[id]=entry
    return true
end
function G.commitPosition(lot,receipt)
    if GoblinQuantTestLot or not lot or not receipt or receipt.lot~=lot
        or GetTime()<receipt.started or GetTime()-receipt.started>180 then return end
    return commit(lot,receipt,print)
end
function G.ledger(msg,say)
    if msg=="" then show(say) return end
    local lookup=msg:match("^show (%d+)$")
    if lookup then detail(entries()[lookup],say) return end
    local id=msg:match("^confirm (%d+)$")
    if not id then say("Usage: /gq ledger [show or confirm] AUCTION_ID") return end
    if entries()[id] then say("Already recorded. No change.") return end
    local lot=GoblinQuantTestLot
    if not eligible(lot) or not validWindow(lot) or pending.id~=id or not pending.after then
        say("REVIEW: no verified collection for this auction.") return
    end
    if not commit(lot,pending,say) then reject(lot,"cash discrepancy") return end
    pending=nil
    GoblinQuantTestLot=nil
    show(say)
end
