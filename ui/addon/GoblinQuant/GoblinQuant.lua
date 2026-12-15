local _,G=...
local frame=CreateFrame("Frame","GoblinQuantFrame",UIParent,"BackdropTemplate")
frame:SetSize(940,548)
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
local wallet=label(664,16,240)
local edit=CreateFrame("EditBox",nil,frame,"InputBoxTemplate")
edit:SetPoint("TOPLEFT",24,-42)
edit:SetSize(570,26)
edit:SetAutoFocus(false)
edit:SetMaxLetters(10016)
edit:SetScript("OnEscapePressed",function(self) self:ClearFocus() end)
local confirm=CreateFrame("CheckButton",nil,frame,"UICheckButtonTemplate")
confirm:SetPoint("TOPLEFT",609,-38)
label(643,48,282,"I am at the EU PvP Horde AH.")
local button=action(16,79,132,"Check list")
local status=label(162,86,738,"Paste one dashboard code above.")
local total=label(18,465,902)
local client=label(18,509,565)
local prev=action(688,500,66,"Prev")
local nextPage=action(853,500,66,"Next")
local pageText=label(776,507,75)
local columns={48,271,375,495,613,738,801}
for i,name in ipairs({"Commodity","Qty / plan","Max each","Live cost","Est. profit","ROI","Status"}) do
    label(columns[i],122,140,yellow..name.."|r")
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
    if not d then return end
    GameTooltip:SetOwner(row,"ANCHOR_RIGHT")
    if GameTooltip.SetItemByID then GameTooltip:SetItemByID(d.item)
    else GameTooltip:SetHyperlink("item:"..d.item) end
    GameTooltip:AddLine("GoblinQuant  #"..d.item.."   Target "..gold(d.target),1,0.8,0.4)
    if d.offer then
        GameTooltip:AddLine("Within cap before gold limit: "..d.offer.n.." for "..gold(d.offer.cost),1,1,1)
        GameTooltip:AddLine("Highest offered unit "..gold(d.offer.top),1,1,1)
    end
    if d.quote then
        local q=d.quote
        GameTooltip:AddLine("Observed "..(clock()-q.at).." seconds ago",1,1,1)
        GameTooltip:AddLine("Highest unit "..gold(q.top).."   Levels "..q.count,1,1,1)
        GameTooltip:AddLine("Max with full wallet: "..d.solo.." / "..d.qty,1,1,1)
        GameTooltip:AddLine("Earlier rows allocated "..gold(d.prior),1,1,1)
    elseif d.solo then
        GameTooltip:AddLine("Max with full wallet: "..d.solo.." / "..d.qty,1,1,1)
    end
    GameTooltip:Show()
end
local rows={}
local pageSize=8
for i=1,pageSize do
    local y=147+(i-1)*38
    local row=CreateFrame("Frame",nil,frame)
    row:SetPoint("TOPLEFT",14,-y)
    row:SetSize(912,35)
    row:EnableMouse(true)
    row:SetScript("OnEnter",tooltip)
    row:SetScript("OnLeave",function() GameTooltip:Hide() end)
    row.bg=row:CreateTexture(nil,"BACKGROUND")
    row.bg:SetAllPoints()
    row.bg:SetColorTexture(0.10,0.17,0.19,i%2==1 and 0.9 or 0.4)
    row.icon=row:CreateTexture(nil,"ARTWORK")
    row.icon:SetSize(25,25)
    row.icon:SetPoint("LEFT",3,0)
    row.cells={}
    for j,x in ipairs(columns) do
        local cell=row:CreateFontString(nil,"OVERLAY","GameFontHighlight")
        cell:SetPoint("LEFT",x-14,0)
        cell:SetWidth((columns[j+1] or 925)-x-4)
        cell:SetWordWrap(false)
        cell:SetJustifyH("LEFT")
        row.cells[j]=cell
    end
    rows[i]=row
end
local list,page,scan={},1,nil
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
            row:Show()
            local color=q and (q.n==d.qty and green or yellow) or (d.error and red or yellow)
            local values={name,(q and q.n or "—").." / "..d.qty,gold(d.cap),
                gold(q and q.cost),gold(q and q.profit),q and q.roi and (q.roi.."%") or "—",
                color..(q and q.reason or d.error or d.state or "Ready").."|r"}
            for j,cell in ipairs(row.cells) do cell:SetText(values[j]) end
        else
            row:Hide()
            for _,cell in ipairs(row.cells) do cell:SetText("") end
        end
    end
end
prev:SetScript("OnClick",function() page=page-1 render() end)
nextPage:SetScript("OnClick",function() page=page+1 render() end)
local function reset(msg)
    scan=nil
    for _,d in ipairs(list) do d.quote,d.error,d.state,d.solo,d.offer=nil,nil,nil,nil,nil end
    status:SetText(msg or "")
    total:SetText("Estimates use 5% AH fee. Gold is allocated in list order. Hover a row for details.")
    button:SetText("Check list")
    render()
end
local function changed()
    local data,err=G.list(edit:GetText(),clock())
    list,page=data or {},1
    confirm:SetChecked(false)
    for _,d in ipairs(list) do
        if C_Item and C_Item.RequestLoadItemDataByID then pcall(C_Item.RequestLoadItemDataByID,d.item) end
    end
    reset(data and (#list.." items. Confirm the market to check prices.") or err)
end
edit:SetScript("OnTextChanged",changed)
confirm:SetScript("OnClick",function() reset("Ready for a new check.") end)
local function market()
    return AuctionHouseFrame and AuctionHouseFrame:IsShown() and confirm:GetChecked()
        and UnitFactionGroup("player")=="Horde" and (not GetCurrentRegion or GetCurrentRegion()==3)
end
local function valid()
    if not scan then return false end
    if not market() then reset("Open the AH and confirm EU PvP Horde.") return false end
    if balance()~=scan.gold then reset("Character gold changed. Check again.") return false end
    if clock()>=list[1].expires or clock()>=scan.untilTime then reset("Check expired. Check again.") return false end
    return true
end
local function finishRow(quote,err,solo)
    local d=list[scan.index]
    d.quote,d.error,d.state,d.solo,d.prior=quote,err,nil,solo,scan.spent
    if quote then
        quote.at=clock()
        scan.spent=scan.spent+quote.cost
        scan.profit=scan.profit+(quote.profit or 0)
    end
    scan.index=scan.index+1
    scan.waiting=false
    scan.nextAt=GetTime()+0.6
    scan.deadline=GetTime()+12
    local done=scan.index>#list
    if done then
        button:SetText("Check again")
        scan.done=true
        scan.untilTime=math.min(scan.untilTime,clock()+30)
    end
    status:SetText((done and "Checked " or "Checking… ")..(scan.index-1).." / "..#list.."    •    Sequential estimates. Hover for quote age.")
    total:SetText("Allocated "..gold(scan.spent).."    Remaining "..gold(scan.gold-scan.spent)..
        "    Est. profit after 5% fee "..gold(list[1].target and scan.profit).."    No purchase.")
    render()
end
local function advance()
    if not valid() or scan.done then return end
    local now=GetTime()
    if now>=scan.deadline then
        if scan.waiting then finishRow(nil,"Timeout") else reset("Auction house busy. Retry later.") end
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
button:SetScript("OnClick",function()
    if scan and not scan.done then reset("Stopped.") return end
    edit:ClearFocus()
    local data,err=G.list(edit:GetText(),clock())
    if not data then reset(err) return end
    if diagnostic()~="Commodity API detected" then reset(diagnostic()) return end
    if not market() then reset("Open the AH and confirm EU PvP Horde.") return end
    list,page=data,1
    reset("Checking live prices…")
    scan={gold=balance(),spent=0,profit=0,index=1,nextAt=0,deadline=GetTime()+12,untilTime=data[1].expires}
    button:SetText("Stop")
    advance()
end)
local function read(d,prior)
    local ah=C_AuctionHouse
    if not ah.HasFullCommoditySearchResults(d.item) then return nil,"Incomplete" end
    local book={}
    for i=1,ah.GetNumCommoditySearchResults(d.item) do
        local row=ah.GetCommoditySearchResultInfo(d.item,i)
        if not row then return nil,"Missing level" end
        book[i]=row
    end
    d.offer=G.evaluate(d,book,true,d.qty*d.cap)
    local solo=G.evaluate(d,book,true,scan.gold)
    local quote,err=G.evaluate(d,book,true,scan.gold-(prior or scan.spent))
    return quote,err,solo and solo.n or 0
end
frame:SetScript("OnEvent",function(_,event,id)
    if event=="AUCTION_HOUSE_CLOSED" then confirm:SetChecked(false) reset("Auction house closed.") return end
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
        if d.item==id and d.quote then
            local ok,q=pcall(read,d,d.prior)
            if not ok or not q or q.n~=d.quote.n or q.cost~=d.quote.cost or q.top~=d.quote.top then
                reset("Prior prices changed. Check again.")
            end
            return
        end
    end
    if scan.done or not scan.waiting or id~=list[scan.index].item then return end
    if GetTime()>=scan.deadline then finishRow(nil,"Timeout") return end
    local ok,quote,err,solo=pcall(read,list[scan.index])
    if not ok then reset("Could not read commodity data. Run /gq info.") return end
    finishRow(quote,err,solo)
end)
local elapsed=0
frame:SetScript("OnUpdate",function(_,dt)
    elapsed=elapsed+dt
    if scan and elapsed>=0.2 then elapsed=0 advance() end
end)
frame:SetScript("OnHide",function() reset() confirm:SetChecked(false) edit:ClearFocus() end)
for _,event in ipairs({"AUCTION_HOUSE_CLOSED","COMMODITY_SEARCH_RESULTS_UPDATED","COMMODITY_SEARCH_RESULTS_ADDED","ITEM_DATA_LOAD_RESULT","PLAYER_MONEY"}) do
    pcall(frame.RegisterEvent,frame,event)
end
SLASH_GOBLINQUANT1="/gq"
SlashCmdList.GOBLINQUANT=function(msg)
    local info=version.."."..build.." / "..interface.." / "..diagnostic()
    if msg=="info" then print("GoblinQuant __VERSION__ / "..info) return end
    client:SetText(info)
    frame:Show()
    changed()
    edit:SetFocus()
    edit:HighlightText()
end
