-- Per-character positions. Only observe player actions. No calls to trade or collect.
local _,G=...
local gold=G.tradeGold
local function positions() return GoblinQuantPositions or {} end
function G.position(id) return positions()[id] end
local function count(id)
    local f=C_Item and C_Item.GetItemCount or GetItemCount
    local ok,n=pcall(f,id,false,false,false)
    if ok and type(n)=="number" and n>=0 then return n end
end
local function name(id)
    return C_Item and C_Item.GetItemNameByID and C_Item.GetItemNameByID(id)
end
local function say(msg) print("GoblinQuant | "..msg) end
local function review(p,msg)
    p.state,p.reason,p.collecting="review",msg,nil
    say(p.name.." / REVIEW / "..msg)
end
local function validQuote(d)
    return d and d.quote and d.at and d.expires and GetServerTime()<d.expires
        and GetServerTime()>=d.at and GetServerTime()-d.at<=30 and not d.liveOnly
        and d.target and d.quote.n>0 and d.quote.cost>0
end
function G.preview(d)
    if not validQuote(d) then return end
    if count(d.item)~=0 then return "SKIP / existing stock or bag count unavailable." end
    for _,r in ipairs(d.book or {}) do
        if r.containsOwnerItem or r.numOwnerItems~=0 then return "SKIP / own or unknown supply." end
    end
    return ("Track first. Buy %d at up to %s each, total %s. After pickup, check again. List all immediately for 2h at %s each if the market holds. Otherwise recheck in 1h."):format(
        d.quote.n,gold(d.quote.top),gold(d.quote.cost),gold(d.target))
end
local active,mail,receipt,post,opened
local quotes={}
local function now() return GetServerTime() end
local function fresh(p)
    local q=quotes[p.item]
    return q and q.untilAt>=now() and G.tradeMarket() and q
end
local function when(t)
    return date and date("%d %b %H:%M",t) or tostring(t)
end
local function instruction(p)
    if p.state=="review" then return "REVIEW / "..p.reason.." / no credit" end
    if p.state=="buy" then
        if not active or active.p~=p or now()>active.deadline then return "STOP / quote expired. Check your purchase before removing." end
        return ("BUY x%d / max %s each / total %s / %ds left"):format(p.n,gold(p.top),gold(p.cost),active.deadline-now())
    end
    if p.state=="paid" then return "Open mailbox. Wait for the matching purchase before collecting." end
    if p.state=="held" then
        if count(p.item)~=p.n then return "REVIEW / bag quantity differs. Do not post." end
        local q=fresh(p)
        if not q then
            if p.retry and p.retry>now() then return "HOLD / recheck "..when(p.retry).." local. Target "..gold(p.unit) end
            return "CHECK AH now / search item. Target "..gold(p.unit).." each."
        end
        if q.price<p.unit then return "HOLD / below target. Recheck "..when(q.retry).." local." end
        return ("LIST NOW x%d at %s each / 2h / click Watch first"):format(p.n,gold(p.unit))
    end
    if p.state=="watch" and post and post.created then return "Checking posting and deposit..." end
    if p.state=="watch" and (not post or post.bad) then return "STOP / check the posting manually" end
    if p.state=="watch" then
        return "POST x"..p.n.." at "..gold(p.unit).." each for 2h in "..math.max(0,post.untilAt-now()).."s. Wait 4s."
    end
    if p.state=="posted" then return "Posted / check mail by "..when(p.checkAt).." local or after payout." end
    return "REVIEW"
end
local function size()
    local n=0
    for _ in pairs(positions()) do n=n+1 end
    return n
end
local draw,show
function G.trackPosition(d,s)
    if not validQuote(d) or not G.tradeMarket() or GoblinQuantTestLot or active or post or receipt
        or opened or G.position(d.item) or size()>=6 or not name(d.item) or count(d.item)~=0 then
        say("Cannot track. Check quote age, bag stock, existing positions and active operations.") return
    end
    for _,r in ipairs(d.book or {}) do
        if r.containsOwnerItem or r.numOwnerItems~=0 then
            say("Skip / own or unknown supply.") return
        end
    end
    local q=d.quote
    if not d.book or #d.book==0 or q.top>d.cap or q.cost>GetMoney() or math.floor(d.target*(100-s.fee)/100)*q.n*100<q.cost*(100+s.roi) then return end
    local p={item=d.item,name=name(d.item),n=q.n,cost=q.cost,top=q.top,unit=d.target,
        state="buy",decision=d.decision,started=now()}
    GoblinQuantPositions=positions()
    GoblinQuantPositions[p.item]=p
    active={p=p,before=GetMoney(),deadline=math.min(d.expires,d.at+30)}
    show()
    say(p.name.." / "..instruction(p))
    return true
end
local function purchase()
    if not active then return end
    local a=active
    local debit=a.before-GetMoney()
    if debit==0 and now()<=a.deadline then return end
    active=nil
    if debit==a.p.cost and now()<=a.deadline and G.tradeMarket() then
        a.p.state="paid"
        say(a.p.name.." / debit observed. Open mailbox to verify purchase.")
    else review(a.p,"expired or unexpected debit") end
end
-- A sale quote is valid only for a complete post-pickup search without owner ambiguity.
local function quote(id)
    local p=G.position(id)
    if not p or (p.state~="held" and p.state~="watch") then return end
    quotes[id]=nil
    local ah=C_AuctionHouse
    if not G.tradeMarket() or not ah.HasFullCommoditySearchResults(id) then return end
    local price
    for i=1,ah.GetNumCommoditySearchResults(id) do
        local r=ah.GetCommoditySearchResultInfo(id,i)
        if not r or not r.unitPrice or r.unitPrice<=0 or not r.quantity or r.quantity<=0
            or r.containsOwnerItem or r.numOwnerItems~=0 then return end
        price=math.min(price or r.unitPrice,r.unitPrice)
    end
    if price then
        if price>=p.unit then p.retry=nil end
        if price<p.unit and (not p.retry or p.retry<=now()) then p.retry=now()+3600 end
        quotes[id]={price=price,untilAt=now()+30,retry=p.retry}
    end
end
local function watch(p)
    local q=fresh(p)
    if not q or q.price<p.unit or p.state~="held" or count(p.item)~=p.n
        or active or post or receipt or GoblinQuantTestLot then return end
    p.state="watch"
    post={p=p,before=GetMoney(),untilAt=q.untilAt}
end
local function owned()
    if not post or not post.p.auction then return end
    local p=post.p
    G.checkOwned(p)
    local ah=C_AuctionHouse
    for i=1,ah.GetNumOwnedAuctions() do
        local a=ah.GetOwnedAuctionInfo(i)
        if a and a.auctionID==p.auction and a.unitPrice and a.unitPrice~=p.unit then p.verified=false end
    end
end
local function finishPost()
    local a=post
    local p=a.p
    pcall(owned)
    post=nil
    quotes[p.item]=nil
    local dep=a.before-GetMoney()
    if a.created and p.verified==true and not a.bad and count(p.item)==0 and dep>=0
        and dep<=p.n*p.unit and not (GoblinQuantLedger or {})[("%.0f"):format(p.auction)] then
        p.state,p.deposit,p.spent="posted",dep,dep
        p.checkAt=now()+7200
        say(p.name.." / posted / observed deposit "..gold(dep))
    elseif not a.created and dep==0 and count(p.item)==p.n and not a.bad then
        p.state="held"
    else review(p,"posting, quantity or debit unclear") end
end
local function resolve(value)
    local found
    for id,p in pairs(positions()) do
        if p.name==value then
            if found then return end
            found=id
        end
    end
    return found
end
-- Compare a multiset of only numeric AH fields. Never retain mail subjects or senders.
local function fingerprint(row)
    if row.incomplete or not row.fields or not row.money then return end
    local id,n=next(row.items)
    if id and next(row.items,id) then return end
    local parts={row.kind,row.money,id or 0,n or 0,row.position or 0}
    for i=1,5 do parts[#parts+1]=row.fields[i] or "?" end
    return table.concat(parts,"/")
end
local function snapshot()
    local r=G.mailRead(resolve)
    if not r or r.shown~=r.total or r.skipped~=0 then return end
    local rows={}
    for _,row in ipairs(r.rows) do
        local k=fingerprint(row)
        if not k or rows[k] then return end
        rows[k]=row
    end
    return rows
end
local function candidate(p,rows)
    local found
    for k,row in pairs(rows) do
        if row.items[p.item] or row.position==p.item then
            if found then return end
            local f=row.fields
            if p.state=="paid" and row.kind=="buyer" and row.money==0 and row.items[p.item]==p.n
                and f[1]==p.cost and f[2]==p.n and count(p.item)==0 then
                found={key=k,amount=0}
            elseif p.state=="posted" and row.kind=="seller" and row.position==p.item then
                row.nameMatch=true
                local _,match=G.compare({shown=1,total=1,rows={row}},p)
                if match then found={key=k,amount=row.money,refund=f[3],fee=f[4],id=("%.0f"):format(p.auction)} end
            end
            if not found then return end
        end
    end
    return found
end
local function readMail()
    if not opened then return end
    local ok,rows=pcall(snapshot)
    mail=ok and rows or nil
end
local function selectMail(p)
    readMail()
    if receipt or not mail or active or post or GoblinQuantTestLot then return end
    local r=candidate(p,mail)
    if not r then return end
    r.lot,r.started,r.before,r.rows=p,GetTime(),GetMoney(),mail
    p.collecting=true
    receipt=r
end
local function checkMail()
    local r=receipt
    if not r then return end
    local p=r.lot
    if GetTime()-r.started>180 or r.bad then
        receipt=nil review(p,"collection timed out or wallet changed") return
    end
    if not opened or not mail then return end
    for k in pairs(mail) do if not r.rows[k] then r.bad=true return end end
    for k in pairs(r.rows) do if k~=r.key and not mail[k] then r.bad=true return end end
    if mail[r.key] then
        if r.after then r.bad=true end
        return
    end
    if GetMoney()-r.before~=r.amount then return end
    if p.state=="paid" and count(p.item)==p.n then
        p.state,p.buyerVerified,p.collecting="held",true,nil
        receipt=nil
        say(p.name.." / purchase verified. Search the item at the AH.")
    elseif p.state=="posted" then r.after=GetMoney() end
end
local function credit(p)
    readMail()
    checkMail()
    local r=receipt
    if not r or r.lot~=p or r.bad or not r.after or not opened or not mail then return end
    if G.commitPosition(p,r) then
        receipt=nil
        GoblinQuantPositions[p.item]=nil
        G.ledger("",print)
    else review(p,"unable to confirm this receipt") receipt=nil end
end
local function line(p)
    if receipt and receipt.lot==p then
        local r=receipt
        if r.bad or not opened or not mail then return "Check mailbox again. No credit." end
        if r.after then
            return "Verify deposit "..gold(p.spent).." / fee "..gold(r.fee).." / net "..gold(r.amount-p.cost-p.spent),"Confirm"
        end
        if not mail[r.key] then return "Checking bag and wallet..." end
        return "Collect ONLY this "..(r.amount==0 and "item x"..p.n or "payout "..gold(r.amount)).." now. Keep inbox open."
    end
    if opened and (p.state=="paid" or p.state=="posted") then
        if receipt then return "Finish the selected receipt first." end
        if mail and candidate(p,mail) then
            return "Receipt found. Select first, then collect this mail only.","Select"
        end
        for _,r in pairs(mail or {}) do
            if r.position==p.item or r.items[p.item] then return "REVIEW / conflicting mail. Do not collect." end
        end
        return "Wait for a complete, matching receipt. Do not collect yet."
    end
    local q=fresh(p)
    local button=not active and not post and not receipt and not GoblinQuantTestLot and p.state=="held" and q and q.price>=p.unit and count(p.item)==p.n and "Watch" or nil
    return instruction(p),button
end
local panel=CreateFrame("Frame",nil,UIParent,"BackdropTemplate")
panel:SetSize(710,285)
panel:SetPoint("TOP",0,-60)
panel:SetFrameStrata("DIALOG")
panel:SetBackdrop({bgFile="Interface\\Buttons\\WHITE8X8"})
panel:SetBackdropColor(0.04,0.085,0.105,0.99)
panel:SetMovable(true)
panel:EnableMouse(true)
panel:RegisterForDrag("LeftButton")
panel:SetScript("OnDragStart",panel.StartMoving)
panel:SetScript("OnDragStop",panel.StopMovingOrSizing)
panel:Hide()
local function label(x,y,w,font)
    local t=panel:CreateFontString(nil,"OVERLAY",font or "GameFontHighlightSmall")
    t:SetPoint("TOPLEFT",x,-y)
    t:SetJustifyH("LEFT")
    t:SetWidth(w)
    return t
end
local title=label(14,12,660,"GameFontNormal")
local function button(x,y,w,text,fn)
    local b=CreateFrame("Button",nil,panel,"UIPanelButtonTemplate")
    b:SetPoint("TOPLEFT",x,-y)
    b:SetSize(w,24)
    b:SetText(text)
    b:SetScript("OnClick",fn)
    return b
end
button(669,6,32,"X",function() panel:Hide() end)
local rows,forget={},nil
for i=1,6 do
    local y=40+(i-1)*36
    local row={name=label(14,y,185),text=label(204,y,330)}
    row.action=button(539,y-2,86,"",function()
        local p=row.p
        if not p or G.position(p.item)~=p then return end
        local _,op=line(p)
        if op~=row.op then draw() return end
        if op=="Confirm" then credit(p)
        elseif op=="Select" then selectMail(p)
        elseif op=="Watch" then watch(p) end
        draw()
    end)
    row.remove=button(628,y-2,73,"Forget",function()
        local p=row.p
        if not p or G.position(p.item)~=p or receipt or post then return end
        if forget==p then
            if active and active.p==p then active=nil end
            GoblinQuantPositions[p.item]=nil
            quotes[p.item]=nil
            forget=nil
            say("Tracking removed. No ledger change.")
        else forget=p end
        draw()
    end)
    rows[i]=row
end
label(14,259,685):SetText("Manual trades only. One mail at a time. Forget removes tracking only. Keep the inbox open for confirmation.")
draw=function()
    G.tradeCount(size())
    if not panel:IsShown() then return end
    local ids={}
    for id in pairs(positions()) do ids[#ids+1]=id end
    table.sort(ids)
    local n,net=0,0
    for _,e in pairs(GoblinQuantLedger or {}) do n=n+1 net=net+e.net end
    title:SetText("Positions   /   "..n.." confirmed   /   net "..gold(net)..(#ids==0 and "   /   Click Track on a fresh Character quote." or ""))
    for i,row in ipairs(rows) do
        local p=positions()[ids[i]]
        row.p=p
        if p then
            local msg,op=line(p)
            row.op=op
            row.name:SetText(p.name.." x"..p.n.."\nPaid / plan "..gold(p.cost))
            row.text:SetText(msg)
            if op then row.action:SetText(op) row.action:Show() else row.action:Hide() end
            if receipt or post then row.remove:Hide()
            else row.remove:SetText(forget==p and "Sure?" or "Forget") row.remove:Show() end
        else
            row.name:SetText("") row.text:SetText("") row.action:Hide() row.remove:Hide()
        end
    end
end
show=function() forget=nil panel:Show() draw() end
function G.togglePositions()
    if panel:IsShown() then panel:Hide() else show() end
end
local function append(t,id)
    local p=G.position(id)
    if not p then return end
    local msg=line(p)
    t:AddLine("GoblinQuant / "..p.n.." x "..gold(p.unit).." target / 2h",1,.8,.35,true)
    t:AddLine(msg,.55,1,.85,true)
end
local function hook()
    if not GameTooltip then return end
    if TooltipDataProcessor and TooltipDataProcessor.AddTooltipPostCall and Enum and Enum.TooltipDataType then
        TooltipDataProcessor.AddTooltipPostCall(Enum.TooltipDataType.Item,function(t,data)
            if t==GameTooltip and data and data.id then append(t,data.id) end
        end)
    else
        GameTooltip:HookScript("OnTooltipSetItem",function(t)
            local _,link=t:GetItem()
            if link then append(t,tonumber(link:match("item:(%d+)"))) end
        end)
    end
end
local events=CreateFrame("Frame")
local dirty,elapsed,retries
local function event(_,e,id)
    if e=="PLAYER_LOGIN" then
        local ok=pcall(hook)
        if not ok then say("Bag tooltip unavailable. Use Positions.") end
        for _,p in pairs(positions()) do
            if p.state=="buy" or p.state=="watch" or p.collecting then review(p,"interrupted by reload") end
        end
        draw()
    elseif e=="AUCTION_HOUSE_SHOW" then
        if size()>0 then show() end
    elseif e=="AUCTION_HOUSE_CLOSED" then
        quotes={}
        if active then review(active.p,"AH closed before debit") active=nil end
        if post and not post.created then post.bad=true end
        panel:Hide()
    elseif e=="MAIL_SHOW" then
        opened,mail,dirty,retries=true,nil,GetTime()+0.5,3
        if size()>0 then show() end
    elseif e=="MAIL_CLOSED" then
        opened,mail,dirty=nil,nil,nil
        panel:Hide()
    elseif e=="MAIL_INBOX_UPDATE" and opened then
        mail,dirty,retries=nil,GetTime()+0.5,3
    elseif e=="PLAYER_MONEY" then
        purchase()
        if receipt then
            local change=GetMoney()-receipt.before
            if change~=0 and change~=receipt.amount or receipt.credited and change~=receipt.amount then receipt.bad=true end
            if change==receipt.amount then receipt.credited=true end
        end
        if post then
            local spent=post.before-GetMoney()
            if spent<0 or post.debit and spent~=post.debit then post.bad=true end
            if spent~=0 then post.debit=spent end
        end
    elseif e=="COMMODITY_SEARCH_RESULTS_UPDATED" or e=="COMMODITY_SEARCH_RESULTS_ADDED" then
        pcall(quote,id)
        if post and not post.created and post.p.item==id then
            local q=fresh(post.p)
            if not q or q.price<post.p.unit then
                if count(id)==post.p.n and GetMoney()==post.before then
                    post.p.state="held"
                    post=nil
                    say("Stop. Market changed. Check again before posting.")
                else post.bad=true end
            end
        end
    elseif post then
        if e=="AUCTION_HOUSE_AUCTION_CREATED" then
            if post.created or type(id)~="number" or id<=0 or now()>post.untilAt then post.bad=true return end
            post.created,post.p.auction=GetTime(),id
            pcall(owned)
        elseif e=="OWNED_AUCTIONS_UPDATED" then pcall(owned)
        elseif e=="AUCTION_HOUSE_POST_ERROR" then post.bad=true end
    end
end
events:SetScript("OnEvent",event)
elapsed=0
events:SetScript("OnUpdate",function(_,dt)
    elapsed=elapsed+dt
    if elapsed<0.25 then return end
    elapsed=0
    if dirty and GetTime()>=dirty then
        dirty=nil
        readMail()
        if not mail and retries>0 then dirty,retries=GetTime()+1,retries-1 end
    end
    if active then purchase() end
    if post then
        if not post.created and not fresh(post.p) and now()<=post.untilAt then post.bad=true end
        if post.created and GetTime()-post.created>=4 or not post.created and (post.bad or now()>post.untilAt) then finishPost() end
    end
    if receipt then checkMail() end
    for id,p in pairs(positions()) do
        if p.state=="held" and count(id)~=p.n then review(p,"bag stock changed") end
        if p.state=="paid" and count(id)~=0 and not (receipt and receipt.lot==p) then
            review(p,"unverified bag stock")
        end
    end
    if panel:IsShown() then draw() end
end)
for _,e in ipairs({"PLAYER_LOGIN","PLAYER_MONEY","MAIL_SHOW","MAIL_CLOSED","MAIL_INBOX_UPDATE",
    "AUCTION_HOUSE_SHOW","AUCTION_HOUSE_CLOSED","AUCTION_HOUSE_AUCTION_CREATED","OWNED_AUCTIONS_UPDATED",
    "AUCTION_HOUSE_POST_ERROR","COMMODITY_SEARCH_RESULTS_UPDATED","COMMODITY_SEARCH_RESULTS_ADDED"}) do
    pcall(events.RegisterEvent,events,e)
end
