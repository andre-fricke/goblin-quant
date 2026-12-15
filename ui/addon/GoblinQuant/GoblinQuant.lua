local _, G = ...
local frame = CreateFrame("Frame", "GoblinQuantFrame", UIParent, "BackdropTemplate")
frame:SetSize(470,306)
frame:SetPoint("CENTER")
frame:SetFrameStrata("DIALOG")
frame:SetBackdrop({bgFile="Interface\\Buttons\\WHITE8X8"})
frame:SetBackdropColor(0.06,0.10,0.11,0.98)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart",frame.StartMoving)
frame:SetScript("OnDragStop",frame.StopMovingOrSizing)
frame:Hide()
local close = CreateFrame("Button",nil,frame,"UIPanelCloseButton")
close:SetPoint("TOPRIGHT")
local function label(y, text)
    local l=frame:CreateFontString(nil,"OVERLAY","GameFontHighlight")
    l:SetPoint("TOPLEFT",18,y)
    l:SetWidth(430)
    l:SetJustifyH("LEFT")
    l:SetText(text)
    return l
end
label(-16,"|cffffcc74GoblinQuant __VERSION__|r   /   Price check only")
label(-44,"Paste one dashboard code below. No gold will be spent.")
local edit=CreateFrame("EditBox",nil,frame,"InputBoxTemplate")
edit:SetPoint("TOPLEFT",24,-65)
edit:SetSize(420,28)
edit:SetAutoFocus(false)
edit:SetMaxLetters(160)
edit:SetScript("OnEscapePressed",function(self) self:ClearFocus() end)
local details=label(-105,"")
local confirm=CreateFrame("CheckButton",nil,frame,"UICheckButtonTemplate")
confirm:SetPoint("TOPLEFT",14,-136)
label(-145,"       I am at the EU PvP Horde auction house.")
local button=CreateFrame("Button",nil,frame,"UIPanelButtonTemplate")
button:SetPoint("TOPLEFT",18,-176)
button:SetSize(180,28)
button:SetText("Check live prices")
local result=label(-216,"")
local client=label(-274,"")
local version, build, _, interface = GetBuildInfo()
local pending, validUntil
local function clock()
    return GetServerTime and GetServerTime()
end
local function gold(c)
    return string.format("%dg %02ds %02dc",math.floor(c/10000),math.floor(c/100)%100,c%100)
end
local function diagnostic()
    local ah=C_AuctionHouse or {}
    for _, name in ipairs({"GetNumCommoditySearchResults","GetCommoditySearchResultInfo",
        "HasFullCommoditySearchResults","IsThrottledMessageSystemReady","SendSearchQuery"}) do
        if type(ah[name])~="function" then return "Missing "..name end
    end
    if interface~=16001 or version~="1.60.1" then return "Unverified client version" end
    if not clock() then return "Missing server time" end
    return "Commodity API detected"
end
local function stop(msg)
    pending,validUntil=nil,nil
    button:Enable()
    result:SetText(msg or "")
end
local function changed()
    stop()
    confirm:SetChecked(false)
    local d,err=G.parse(edit:GetText(),clock())
    if not d then details:SetText(edit:GetText()=="" and "Waiting for a code." or err) return end
    local name=C_Item and C_Item.GetItemNameByID and C_Item.GetItemNameByID(d.item)
    details:SetText((name or "Item").." #"..d.item.."   x"..d.qty.."   Max each "..gold(d.cap))
end
edit:SetScript("OnTextChanged",changed)
confirm:SetScript("OnClick",function() stop() end)
local function atAH()
    return AuctionHouseFrame and AuctionHouseFrame:IsShown()
end
local function market()
    if UnitFactionGroup("player")~="Horde" then return false end
    if GetCurrentRegion and GetCurrentRegion()~=3 then return false end
    return confirm:GetChecked()
end
button:SetScript("OnClick",function()
    stop()
    edit:ClearFocus()
    local d,err=G.parse(edit:GetText(),clock())
    if not d then stop(err) return end
    if diagnostic()~="Commodity API detected" then stop(diagnostic()) return end
    if not atAH() then stop("Open the auction house first.") return end
    if not market() then stop("Check the market and confirm EU PvP Horde.") return end
    local ah=C_AuctionHouse
    if not ah.IsThrottledMessageSystemReady() then stop("Auction house busy. Retry later.") return end
    pending=d
    validUntil=math.min(clock()+12,d.expires)
    button:Disable()
    result:SetText("Waiting for fresh price levels…")
    local order=Enum and Enum.AuctionHouseSortOrder and Enum.AuctionHouseSortOrder.Price or 0
    local key={itemID=d.item,itemLevel=0,itemSuffix=0,battlePetSpeciesID=0}
    local ok,sent=pcall(ah.SendSearchQuery,key,{{sortOrder=order,reverseSort=false}},false)
    if not ok or sent==false then stop("Search unavailable. Try again at the AH.") end
end)
local function read(d)
    local ah=C_AuctionHouse
    if not ah.HasFullCommoditySearchResults(d.item) then return nil,"Incomplete results. Check again." end
    local rows={}
    for i=1,ah.GetNumCommoditySearchResults(d.item) do
        local row=ah.GetCommoditySearchResultInfo(d.item,i)
        if not row then return nil,"Missing price level." end
        rows[i]=row
    end
    return G.evaluate(d,rows,true)
end
frame:SetScript("OnEvent",function(_,event,id)
    if event=="AUCTION_HOUSE_CLOSED" then confirm:SetChecked(false) stop("Auction house closed.") return end
    local d=pending
    if not d or id~=d.item then return end
    if not atAH() or not market() or clock()>=validUntil then stop("Check expired.") return end
    local ok,quote,err=pcall(read,d)
    if not ok then stop("Could not read commodity data. Run /gq info.") return end
    if not quote then stop(err) return end
    if d.cost and (d.cost~=quote.cost or d.top~=quote.top or d.count~=quote.count) then
        stop("Prices changed. Run a new check.") return
    end
    if d.cost then return end
    d.cost,d.top,d.count=quote.cost,quote.top,quote.count
    stop("|cff73deaeWithin limit|r   "..d.qty.." units   Total "..gold(quote.cost)..
        "\nHighest unit "..gold(quote.top).."   Levels "..quote.count.."   Estimate only.")
    validUntil=math.min(clock()+30,d.expires)
    pending=d
end)
frame:SetScript("OnUpdate",function()
    if validUntil and clock()>=validUntil then stop("Check expired. Check again.") end
end)
frame:SetScript("OnHide",function() stop() confirm:SetChecked(false) edit:ClearFocus() end)
local events=true
for _,event in ipairs({"AUCTION_HOUSE_CLOSED","COMMODITY_SEARCH_RESULTS_UPDATED","COMMODITY_SEARCH_RESULTS_ADDED"}) do
    if not pcall(frame.RegisterEvent,frame,event) then events=false end
end
SLASH_GOBLINQUANT1="/gq"
SlashCmdList.GOBLINQUANT=function(msg)
    local info=version.."."..build.." / "..interface.." / "..diagnostic()
    if not events then info=info.." / Event unavailable" end
    if msg=="info" then print("GoblinQuant __VERSION__ / "..info) return end
    client:SetText(info)
    frame:Show()
    changed()
    edit:SetFocus()
    edit:HighlightText()
end
