local _,G=...
local frame=CreateFrame("Frame","GoblinQuantFrame",UIParent,"BackdropTemplate")
frame:SetSize(1170,626)
if UIParent and UIParent.GetWidth then frame:SetScale(math.min(1,(UIParent:GetWidth()-20)/1170,(UIParent:GetHeight()-20)/626)) end
frame:SetPoint("CENTER")
frame:SetFrameStrata("DIALOG")
frame:SetBackdrop({bgFile="Interface\\Buttons\\WHITE8X8"})
frame:SetBackdropColor(0.055,0.09,0.105,0.99)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart",frame.StartMoving)
frame:SetScript("OnDragStop",frame.StopMovingOrSizing)
frame:Hide()
local close=CreateFrame("Button",nil,frame,"UIPanelCloseButton")
close:SetPoint("TOPRIGHT")
local function label(x,y,w,text)
    local l=frame:CreateFontString(nil,"OVERLAY","GameFontHighlight")
    l:SetPoint("TOPLEFT",x,-y)
    l:SetWidth(w)
    l:SetWordWrap(false)
    l:SetJustifyH("LEFT")
    l:SetText(text or "")
    return l
end
local function action(x,y,w,title)
    local b=CreateFrame("Button",nil,frame,"UIPanelButtonTemplate")
    b:SetPoint("TOPLEFT",x,-y)
    b:SetSize(w,26)
    b:SetText(title)
    return b
end
local green,yellow,red="|cff73deae","|cffffcc74","|cffff9488"
label(18,16,600,yellow.."GoblinQuant __VERSION__|r    /    Read only    /    No gold will be spent")
local wallet=label(846,16,284)
local edit=CreateFrame("EditBox",nil,frame,"InputBoxTemplate")
edit:SetPoint("TOPLEFT",24,-42)
edit:SetSize(780,26)
edit:SetAutoFocus(false)
edit:SetMaxLetters(10016)
edit:SetScript("OnEscapePressed",function(self) self:ClearFocus() end)
local watchLabel=label(22,48,780,green.."Automatic watchlist|r    /    Use /gq for a manual code.")
watchLabel:Hide()
local confirm=CreateFrame("CheckButton",nil,frame,"UICheckButtonTemplate")
confirm:SetPoint("TOPLEFT",824,-38)
label(858,48,294,"I am at the EU PvP Horde AH.")
local button=action(16,79,132,"Check list")
local status=label(162,86,738,"Paste one dashboard code above.")
local total=label(18,540,1132)
local client=label(18,590,650)
local prev=action(898,578,66,"Prev")
local nextPage=action(1063,578,66,"Next")
local pageText=label(986,585,75)
local columns={78,280,375,470,568,665,765,868,928,988,1050}
for i,name in ipairs({"Commodity","Qty / plan","Snapshot","Live min","Sell target","Cost","Est. profit","ROI","ETA","Risk","Status"}) do
    label(columns[i],191,140,yellow..name.."|r")
end
local modes={0,10,50,100,500}
local mode=0
local budgets={}
label(18,120,100,"Budget")
for i,v in ipairs(modes) do budgets[i]=action(96+(i-1)*95,113,91,v==0 and "Character" or v.."g") end
label(598,120,550,"Virtual budgets use the same price levels. No additional queries.")
local fields={}
local settings
for i,key in ipairs({"reserve","limit","risky","roi","fee"}) do
    local x=18+176*(i-1)
    label(x,156,120,({"Reserve %","Per item %","Risk cap %","Min ROI %","AH fee %"})[i])
    local field=CreateFrame("EditBox",nil,frame,"InputBoxTemplate")
    field:SetPoint("TOPLEFT",x+98,-149)
    field:SetSize(55,24)
    field:SetAutoFocus(false)
    field:SetMaxLetters(4)
    field:SetNumeric(true)
    fields[key]=field
end
local apply=action(900,148,104,"Apply")
local defaults=action(1014,148,117,"Defaults")
local function setFields(s)
    for k,f in pairs(fields) do f:SetText(tostring(s[k])) end
end
local version,build,_,interface=GetBuildInfo()
local function clock() return GetServerTime and GetServerTime() end
local function gold(c)
    if not c then return "—" end
    local x=math.abs(c)
    return (c<0 and "-" or "")..string.format("%dg %02ds %02dc",math.floor(x/10000),math.floor(x/100)%100,x%100)
end
local function balance()
    if not GetMoney then return nil end
    local ok,v=pcall(GetMoney)
    if ok and type(v)=="number" and v>=0 then return v end
end
local function diagnostic()
    local ah=C_AuctionHouse or {}
    for _,name in ipairs({"GetNumCommoditySearchResults","GetCommoditySearchResultInfo",
        "HasFullCommoditySearchResults","IsThrottledMessageSystemReady","SendSearchQuery"}) do
        if type(ah[name])~="function" then return "Missing "..name end
    end
    if interface~=16001 or version~="1.60.1" then return "Unverified client version" end
    if not clock() then return "Missing server time" end
    if not balance() then return "Gold unavailable" end
    return "Commodity API detected"
end
local function itemInfo(id)
    local api=C_Item or {}
    local name=api.GetItemNameByID and api.GetItemNameByID(id)
    local icon=api.GetItemIconByID and api.GetItemIconByID(id)
    if not name and api.GetItemInfo then name=api.GetItemInfo(id) end
    return name or ("Item #"..id),icon or 134400
end
local function tooltip(row)
    local d=row.deal
    if not d or d.liveOnly then return end
    GameTooltip:SetOwner(row,"ANCHOR_RIGHT")
    if GameTooltip.SetItemByID then GameTooltip:SetItemByID(d.item)
    else GameTooltip:SetHyperlink("item:"..d.item) end
    GameTooltip:AddLine("GoblinQuant  #"..d.item.."   Target "..gold(d.target),1,0.8,0.4)
    GameTooltip:AddLine("Buy limit "..gold(d.cap).." per unit   Allocation cap "..gold(d.limit),1,1,1)
    if d.live and d.ask then
        local diff=d.live-d.ask
        GameTooltip:AddLine("Live vs snapshot "..gold(diff).." ("..string.format("%+.1f%%",100*diff/d.ask)..")",1,1,1)
    end
    GameTooltip:AddLine("Estimated sales at target: "..((d.rate or 0)>0 and string.format("%.2f / h",d.rate/1000) or "unknown"),1,1,1)
    if d.at then GameTooltip:AddLine("Observed "..(clock()-d.at).." seconds ago",1,1,1) end
    if d.quote then
        local q=d.quote
        GameTooltip:AddLine("Average "..gold(math.floor(q.cost/q.n+0.5)).."   Highest "..gold(q.top).."   Levels "..q.count,1,1,1)
    end
    if d.solo then GameTooltip:AddLine("Max with full wallet before limits: "..d.solo.." / "..d.qty,1,1,1) end
    if (row.track:IsShown() or row.skip) and G.preview and not G.position(d.item) then
        local plan=G.preview(d)
        if plan then GameTooltip:AddLine(plan,0.5,1,0.8,true) end
    end
    GameTooltip:Show()
end
local rows={}
local pageSize=8
for i=1,pageSize do
    local y=215+(i-1)*38
    local row=CreateFrame("Frame",nil,frame)
    row:SetPoint("TOPLEFT",14,-y)
    row:SetSize(1142,35)
    row:EnableMouse(true)
    row:SetScript("OnEnter",tooltip)
    row:SetScript("OnLeave",function() GameTooltip:Hide() end)
    row.bg=row:CreateTexture(nil,"BACKGROUND")
    row.bg:SetAllPoints()
    row.bg:SetColorTexture(0.10,0.17,0.19,i%2==1 and 0.9 or 0.4)
    row.icon=row:CreateTexture(nil,"ARTWORK")
    row.icon:SetSize(25,25)
    row.icon:SetPoint("LEFT",32,0)
    row.include=CreateFrame("CheckButton",nil,row,"UICheckButtonTemplate")
    row.include:SetPoint("LEFT",0,0)
    row.include:SetSize(28,28)
    row.cells={}
    for j,x in ipairs(columns) do
        local cell=row:CreateFontString(nil,"OVERLAY","GameFontHighlight")
        cell:SetPoint("LEFT",x-14,0)
        cell:SetWidth((columns[j+1] or 1158)-x-4)
        cell:SetWordWrap(false)
        cell:SetJustifyH("LEFT")
        row.cells[j]=cell
    end
    rows[i]=row
end
local list,page,scan={},1,nil
local trades=action(708,578,165,"Positions")
trades:SetScript("OnClick",function() G.togglePositions() end)
local function render()
    local pages=math.max(1,math.ceil(#list/pageSize))
    page=math.max(1,math.min(page,pages))
    pageText:SetText(page.." / "..pages)
    wallet:SetText("Character gold   "..gold(balance()))
    for i,row in ipairs(rows) do
        local d=list[(page-1)*pageSize+i]
        row.deal=d
        if d then
            local q=d.quote
            local name,icon=itemInfo(d.item)
            row.icon:SetTexture(icon)
            local plan=q and mode==0 and scan and scan.done and G.preview(d)
            local skip=plan and plan:find("^SKIP")
            row.skip=skip
            if plan and not skip and not G.position(d.item) then
                row.track:Show()
                row.cells[11]:SetWidth(38)
            else row.track:Hide() row.cells[11]:SetWidth(104) end
            row:Show()
            row.include:SetChecked(not d.excluded)
            local reason=skip and "Skip" or d.liveOnly and d.live and "Live only" or d.why or d.error or d.state or (q and (q.n==d.qty and "Planned" or "Partial")) or "Ready"
            local color=q and (q.n==d.qty and green or yellow) or (d.error and red or yellow)
            local tint=d.live and d.ask and (d.live>d.ask and red or green) or ""
            local values={name,d.liveOnly and "—" or (q and q.n or "—").." / "..d.qty,gold(d.ask),
                tint..gold(d.live).."|r",gold(d.target),gold(q and q.cost),gold(q and q.profit),
                q and q.roi and (q.roi.."%") or "—",q and q.hours and (q.hours.."h") or "—",
                d.liveOnly and "—" or d.risk==0 and green.."Low|r" or yellow.."High|r",color..(row.track:IsShown() and q and (q.n==d.qty and "Full" or "Part") or reason).."|r"}
            for j,cell in ipairs(row.cells) do cell:SetText(values[j]) end
        else
            row:Hide()
            for _,cell in ipairs(row.cells) do cell:SetText("") end
        end
    end
end
prev:SetScript("OnClick",function() page=page-1 render() end)
nextPage:SetScript("OnClick",function() page=page+1 render() end)
local automatic,opened,pending
local function identity(api,...)
    if type(api)~="function" then return end
    local ok,value=pcall(api,...)
    if ok and (type(value)=="string" or type(value)=="number") then
        return tostring(value):match("^%s*(.-)%s*$")
    end
end
local function binding(previous)
    -- Keep the original kind of binding across logins, even if a name becomes available later.
    local id=identity(GetRealmID)
    if id and id:match("^%d+$") and tonumber(id)>0 and
        (not previous or tostring(previous):match("^id:")) then
        return "id:"..id,"realm ID"
    end
    local name=identity(GetRealmName)
    if name and name~="" and (not previous or previous==name) then return name,"realm name" end
    local guid=identity(UnitGUID,"player")
    if guid and guid:match("^Player%-%d+%-%x+$") and not guid:match("%-0+$") then
        return "character:"..guid,"this character"
    end
end
local function location(rebind)
    if not (AuctionHouseFrame and AuctionHouseFrame:IsShown()) then return nil,"Open the auction house first." end
    if not GetCurrentRegion or GetCurrentRegion()~=3 or UnitFactionGroup("player")~="Horde" then
        return nil,"EU region and Horde character required."
    end
    local zone=identity(GetRealZoneText)
    if zone~="Thunder Bluff" and zone~="Orgrimmar" and zone~="Undercity" then
        return nil,"Use the AH in Thunder Bluff, Orgrimmar or Undercity."
    end
    local previous=GoblinQuantAuto
    if rebind then previous=nil end
    local key,kind=binding(previous)
    if not key then return nil,"Realm and character identity unavailable. Use /gq for a manual check." end
    return key,kind
end
local function watch()
    local t,now=G.referenceStamp,clock()
    if t and now and t<=now and G.referenceState then
        if now>=t+5400 then return nil,"Watchlist expired. Reload after the next Mac import." end
        if G.referenceState=="pending" then return nil,"Waiting for a V3 decision. Reload after Mac sync." end
        if G.referenceState=="emptyV3" then return nil,"Adaptive V3: No new purchases. No price check needed." end
        if G.referenceState=="empty" then return nil,"No candidates on the general list. No price check needed." end
    end
    if not t or not now or t>now or not G.referenceCode or not G.referenceCode:find("^GQ[34]:eu%-2%-113:"..t..":") then return nil,"Waiting for a watchlist. Log in again after a Mac import." end
    local data,err=G.list(G.referenceCode,t)
    if not data then return nil,err end
    for _,d in ipairs(data) do
        d.expires=t+5400
        if now>=d.expires then
            d.target,d.ask,d.rate,d.risk,d.cap,d.qty,d.expires=nil,nil,nil,nil,1,1,now+600
            d.liveOnly=true
        end
    end
    return data
end
local function record(budget)
    if not scan or not scan.done or not scan.source or (not scan.expired and clock()>=scan.untilTime) then return end
    local rows={table.concat({scan.decision and "AH2" or "AH1","eu-2-113",scan.source,scan.completed,mode,budget,
        settings.reserve,settings.limit,settings.risky,settings.roi,settings.fee,#list},":")}
    if scan.decision then
        rows[1]=table.concat({rows[1],scan.decision,tonumber(build) or 0,scan.expiry,scan.started},":")
    end
    for _,d in ipairs(list) do
        local q=d.quote or {}
        local state=d.excluded and 1 or d.error=="Timeout" and 2 or not d.book and 3
            or not d.live and 4 or d.liveOnly and 5 or q.n and 6 or 7
        rows[#rows+1]=table.concat({d.item,d.at or 0,d.ask or 0,d.live or 0,d.target or 0,
            q.n or 0,q.cost or 0,q.profit or 0,q.hours or 0,state},":")
        if scan.decision then rows[#rows]=rows[#rows]..":"..(q.top or 0) end
    end
    if type(GoblinQuantScans)~="table" then GoblinQuantScans={} end
    local log=GoblinQuantScans
    if not scan.saved then
        if #log>=30 then table.remove(log,1) end
        log[#log+1]=""
        scan.saved=true
    end
    log[#log]=table.concat(rows,",")
end
local function recalculate()
    if not settings then return end
    if automatic and list[1] and clock()>=list[1].expires then list={} scan=nil end
    local goldBudget=mode==0 and (balance() or 0) or mode*10000
    local held={}
    if mode==0 and G.position then
        for _,d in ipairs(list) do
            if G.position(d.item) then
                held[d]=true
                d.wasExcluded=d.excluded
                d.excluded=true
            end
        end
    end
    local a=G.allocate(list,goldBudget,settings)
    for d in pairs(held) do
        d.excluded,d.wasExcluded,d.why=d.wasExcluded,nil,"Tracked"
    end
    record(goldBudget)
    for i,v in ipairs(modes) do
        budgets[i]:SetText((v==mode and green or "")..(v==0 and "Character" or v.."g").."|r")
    end
    total:SetText((mode==0 and "Character" or "Virtual "..mode.."g")..
        "    Reserve "..gold(a.reserve).."    Allocated "..gold(a.spent)..
        "    Free "..gold(a.remaining).."    Est. profit after "..settings.fee.."% fee "..gold(a.profit))
    render()
end
for i,buttonMode in ipairs(budgets) do
    local value=modes[i]
    buttonMode:SetScript("OnClick",function() mode=value recalculate() end)
end
for _,row in ipairs(rows) do
    local slot=row
    slot.include:SetScript("OnClick",function(self)
        if slot.deal then slot.deal.excluded=not self:GetChecked() recalculate() end
    end)
end
local function saveSettings()
    local s={}
    for k,f in pairs(fields) do s[k]=tonumber(f:GetText()) f:ClearFocus() end
    if not G.settings(s) then
        status:SetText(red.."Use 0–100%, ROI 0–999%. Risk cap cannot exceed per-item cap. Previous settings kept.|r")
        setFields(settings)
        return
    end
    settings=s
    GoblinQuantSettings=s
    status:SetText("Limits saved. Estimates recalculated.")
    recalculate()
end
apply:SetScript("OnClick",saveSettings)
defaults:SetScript("OnClick",function() setFields(G.defaults) saveSettings() end)
for _,f in pairs(fields) do
    f:SetScript("OnEnterPressed",saveSettings)
    f:SetScript("OnEscapePressed",function(self) self:ClearFocus() setFields(settings) end)
end
local function reset(msg)
    scan=nil
    for _,d in ipairs(list) do d.quote,d.error,d.state,d.solo,d.book,d.at,d.live,d.why=nil,nil,nil,nil,nil,nil,nil,nil end
    status:SetText(msg or "")
    total:SetText("Select a budget and check prices. Hover a row for details. Estimates only.")
    button:SetText("Check list")
    render()
end
local function changed()
    -- Text events may arrive a frame after the edit box was last changed.
    if automatic or pending then return end
    local data,err=G.list(edit:GetText(),clock())
    list,page=data or {},1
    confirm:SetChecked(false)
    for _,d in ipairs(list) do
        if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID,d.item) end
    end
    reset(data and ((list[1].decision and "Adaptive V3 · " or "")..#list.." items. Confirm the market to check prices.") or err)
    recalculate()
end
edit:SetScript("OnTextChanged",changed)
confirm:SetScript("OnClick",function() reset("Ready for a new check.") end)
local function market()
    return AuctionHouseFrame and AuctionHouseFrame:IsShown() and confirm:GetChecked()
        and UnitFactionGroup("player")=="Horde" and (not GetCurrentRegion or GetCurrentRegion()==3)
end
local function valid()
    if not scan then return false end
    if not market() or (automatic and (not GoblinQuantAuto or location()~=GoblinQuantAuto)) then reset("Open the AH and confirm EU PvP Horde.") return false end
    if mode==0 and balance()~=scan.gold then reset("Character gold changed. Check again.") return false end
    if clock()>=list[1].expires or clock()>=scan.untilTime then
        if scan.decision and not scan.done then
            scan.done,scan.expired,scan.completed=true,true,clock()
            for _,d in ipairs(list) do
                d.quote,d.book,d.ask,d.target,d.live=nil,nil,nil,nil,nil
            end
            record(mode==0 and scan.gold or mode*10000)
        end
        if automatic and clock()>=list[1].expires then list={} end
        reset("Check expired. Check again.") return false end
    return true
end
function G.tradeMarket()
    if not market() then return false end
    local key=location()
    return key and (not GoblinQuantAuto or key==GoblinQuantAuto)
end
function G.tradeCount(n) trades:SetText("Positions ("..n..")") end
G.tradeGold=gold
for _,slot in ipairs(rows) do
    local row=slot
    local b=CreateFrame("Button",nil,row,"UIPanelButtonTemplate")
    row.track=b
    b:SetSize(64,24)
    b:SetPoint("RIGHT",-2,0)
    b:Hide()
    b:SetText("Track")
    b:SetScript("OnClick",function()
        if mode~=0 or not scan or not scan.done or not valid() then return end
        local d=row.deal
        if d and d.quote and G.trackPosition(d,settings) then
            reset("Tracking purchase. Buy manually at the displayed total only.")
        end
    end)
end
local function finishRow(book,err,solo)
    local d=list[scan.index]
    d.book,d.error,d.state,d.solo=book,err,nil,solo
    d.at=book and clock() or nil
    scan.index=scan.index+1
    scan.waiting=false
    scan.nextAt=GetTime()+0.6
    scan.deadline=GetTime()+12
    local done=scan.index>#list
    if done then
        button:SetText("Check again")
        scan.done=true
        scan.completed=clock()
        scan.untilTime=math.min(scan.untilTime,clock()+30)
    end
    status:SetText((done and "Checked " or "Checking… ")..(scan.index-1).." / "..#list.."    •    Sequential estimates. Hover for quote age.")
    recalculate()
end
local function timeout()
    local d=list[scan.index]
    if not d.retried and clock()+14<scan.untilTime then
        d.retried=true
        scan.waiting=false
        scan.nextAt=GetTime()+1.5
        scan.deadline=GetTime()+14
        d.state="Retrying"
        render()
        return
    end
    finishRow(nil,"Timeout")
end
local function advance()
    if not valid() or scan.done then return end
    local now=GetTime()
    if now>=scan.deadline then
        if scan.waiting then timeout() else reset("Auction house busy. Retry later.") end
        return
    end
    if scan.waiting or now<scan.nextAt then return end
    local ah=C_AuctionHouse
    local d=list[scan.index]
    local ready,canSend=pcall(ah.IsThrottledMessageSystemReady)
    if not ready then reset("Could not check AH availability.") return end
    if not canSend then
        d.state="AH busy"
        scan.nextAt=now+0.5
        render()
        return
    end
    scan.waiting=true
    scan.deadline=now+12
    d.state="Checking"
    render()
    local order=Enum and Enum.AuctionHouseSortOrder and Enum.AuctionHouseSortOrder.Price or 0
    local key={itemID=d.item,itemLevel=0,itemSuffix=0,battlePetSpeciesID=0}
    local ok,sent=pcall(ah.SendSearchQuery,key,{{sortOrder=order,reverseSort=false}},false)
    if not ok or sent==false then reset("Search unavailable. Try again at the AH.") end
end
local function start()
    if G.probeScanning and G.probeScanning() then
        reset("Probe scan active. Use /gq probe stop first.")
        return
    end
    if scan and not scan.done then reset("Stopped.") return end
    edit:ClearFocus()
    local data,err
    if automatic then data,err=watch() else data,err=G.list(edit:GetText(),clock()) end
    if not data then reset(err) return end
    if automatic then
        for _,d in ipairs(data) do
            if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID,d.item) end
        end
    end
    if diagnostic()~="Commodity API detected" then reset(diagnostic()) return end
    if not market() or (automatic and (not GoblinQuantAuto or location()~=GoblinQuantAuto)) then reset("Open the AH and confirm EU PvP Horde.") return end
    for i,d in ipairs(data) do d.excluded=list[i] and list[i].item==d.item and list[i].excluded end
    list,page=data,1
    reset("Checking live prices…")
    scan={gold=balance(),spent=0,profit=0,index=1,nextAt=0,deadline=GetTime()+12,untilTime=data[1].expires}
    scan.started=clock()
    scan.decision=data[1].decision
    scan.expiry=automatic and G.referenceStamp+5400 or data[1].expires
    scan.source=automatic and G.referenceStamp or tonumber(edit:GetText():match("^%s*GQ[34]:eu%-2%-113:(%d+)") or "")
    if automatic then
        client:SetText((scan.decision and "Adaptive V3 · " or "").."Watchlist age "..math.floor((clock()-G.referenceStamp)/60).." min   /   "..
            (data[1].liveOnly and "Live prices only. Log in again for new targets." or "Auto check enabled"))
    end
    button:SetText("Stop")
    advance()
end
button:SetScript("OnClick",start)
local function autoStart()
    if G.probeScanning and G.probeScanning() then return end
    if not GoblinQuantAuto or location()~=GoblinQuantAuto then return end
    settings=G.settings(GoblinQuantSettings) and GoblinQuantSettings or G.defaults
    setFields(settings)
    automatic=true
    edit:ClearFocus()
    edit:Hide()
    watchLabel:Show()
    client:SetText("")
    list={}
    reset("Loading watchlist…")
    confirm:SetChecked(true)
    frame:Show()
    start()
end
local function read(d)
    local ah=C_AuctionHouse
    if not ah.HasFullCommoditySearchResults(d.item) then return nil,"Incomplete" end
    local book={}
    for i=1,ah.GetNumCommoditySearchResults(d.item) do
        local row=ah.GetCommoditySearchResultInfo(d.item,i)
        if not row then return nil,"Missing level" end
        book[i]={unitPrice=row.unitPrice,quantity=row.quantity,numOwnerItems=row.numOwnerItems,containsOwnerItem=row.containsOwnerItem}
    end
    local _,err=G.evaluate(d,book,true,d.qty*d.cap)
    if err=="Invalid data" then return nil,err end
    local solo=G.evaluate(d,book,true,scan.gold)
    return book,err,solo and solo.n or 0
end
frame:SetScript("OnEvent",function(_,event,id)
    if event=="AUCTION_HOUSE_SHOW" then
        if not opened and GoblinQuantAuto and C_Timer and C_Timer.After then
            local ticket={}
            pending=ticket
            C_Timer.After(1,function() if pending==ticket then pending=nil autoStart() end end)
        end
        opened=true
        return
    end
    if event=="AUCTION_HOUSE_CLOSED" then opened,pending=false,nil confirm:SetChecked(false) reset("Auction house closed.") return end
    if event=="ITEM_DATA_LOAD_RESULT" then
        if frame:IsShown() then
            for _,d in ipairs(list) do if d.item==id then render() break end end
        end
        return
    end
    if event=="PLAYER_MONEY" then if scan then valid() else render() end return end
    if not valid() then return end
    for i=1,scan.index-1 do
        local d=list[i]
        if d.item==id and d.book then
            local ok,book=pcall(read,d)
            if not ok or not book or #book~=#d.book then reset("Prior prices changed. Check again.") return end
            for n,r in ipairs(book) do
                local old=d.book[n]
                if r.unitPrice~=old.unitPrice or r.quantity~=old.quantity or r.numOwnerItems~=old.numOwnerItems
                    or r.containsOwnerItem~=old.containsOwnerItem then
                    reset("Prior prices changed. Check again.") return
                end
            end
            return
        end
    end
    if scan.done or not scan.waiting or id~=list[scan.index].item then return end
    if GetTime()>=scan.deadline then timeout() return end
    local ok,quote,err,solo=pcall(read,list[scan.index])
    if not ok then reset("Could not read commodity data. Run /gq info.") return end
    finishRow(quote,err,solo)
end)
local elapsed=0
frame:SetScript("OnUpdate",function(_,dt)
    elapsed=elapsed+dt
    if automatic and not scan and list[1] and clock()>=list[1].expires then
        list={}
        reset("Watchlist expired. Check again for live prices.")
    end
    if scan and elapsed>=0.2 then
        elapsed=0
        advance()
        if scan and scan.done then
            for _,row in ipairs(rows) do
                if row.track:IsShown() and not G.preview(row.deal) then row.track:Hide() end
            end
        end
    end
end)
frame:SetScript("OnHide",function() reset() confirm:SetChecked(false) edit:ClearFocus() end)
for _,event in ipairs({"AUCTION_HOUSE_SHOW","AUCTION_HOUSE_CLOSED","COMMODITY_SEARCH_RESULTS_UPDATED","COMMODITY_SEARCH_RESULTS_ADDED","ITEM_DATA_LOAD_RESULT","PLAYER_MONEY"}) do
    pcall(frame.RegisterEvent,frame,event)
end
SLASH_GOBLINQUANT1="/gq"
SlashCmdList.GOBLINQUANT=function(msg)
    local journal=msg:match("^ledger%s+(.*)$")
    if msg=="positions" then G.togglePositions() return end
    if journal or msg=="ledger" then
        if not G.ledger then print("Restart WoW to load the updated addon.") return end
        if G.probeBusy and G.probeBusy() then print("Wait for the current probe to finish.") return end
        G.ledger(journal or "",print)
        return
    end
    local probe=msg:match("^probe%s+(.*)$")
    if probe or msg=="probe" then
        if not G.probe then
            print("GoblinQuant: restart WoW to load the updated addon.")
            return
        end
        G.probe(probe or "")
        return
    end
    pending=nil
    if msg=="off" then
        GoblinQuantAuto=nil
        frame:Hide()
        print("GoblinQuant auto check off.")
        return
    end
    if msg=="auto" then
        local realm,detail=location(true)
        if not realm then print("GoblinQuant: "..detail) return end
        GoblinQuantAuto=realm
        opened=true
        print("GoblinQuant auto check enabled for EU PvP Horde ("..detail.."). Use /gq off to disable.")
        autoStart()
        return
    end
    local info=version.."."..build.." / "..interface.." / "..diagnostic()
    if msg=="info" then
        local key,detail=location()
        print("GoblinQuant __VERSION__ / "..info.." / "..detail)
        if key and GoblinQuantAuto and key~=GoblinQuantAuto then print("Different binding. Confirm EU PvP Horde with /gq auto.") end
        return
    end
    automatic=false
    watchLabel:Hide()
    edit:Show()
    client:SetText(info)
    settings=G.settings(GoblinQuantSettings) and GoblinQuantSettings or G.defaults
    setFields(settings)
    frame:Show()
    changed()
    edit:SetFocus()
    edit:HighlightText()
end
