-- Optional diagnostic only. No dependency on the main addon's saved variables.
local addon,G=...
local integrated=addon=="GoblinQuant"
local lotKey=integrated and "GoblinQuantTestLot" or "GoblinQuantProbeLot"
local logKey=integrated and "GoblinQuantDiagnostics" or "GoblinQuantProbeLog"
local frame = CreateFrame("Frame")
local version, build, _, interface = GetBuildInfo()
local mailShown,mailUpdated,before
local run, deadline, nextAt, pending, partial
local function say(s)
    if integrated then s=s:gsub("/gqprobe","/gq probe") end
    print("GQ Probe | "..s)
end
local function begin(mode)
    run = {mode=mode, version=version, build=build, interface=interface,
           started=GetTime(), rows={}, events={}}
    if type(GetServerTime)=="function" then run.server=GetServerTime() end
    _G[logKey]=_G[logKey] or {}
    table.insert(_G[logKey],run)
    if #_G[logKey]>8 then table.remove(_G[logKey],1) end
end
local function summary(r)
    if not r then say("No report.") return end
    say(version==r.version and ("Build "..r.build.." / "..r.mode) or tostring(r.version))
    if r.mode=="mail" then G.mailSummary(r,say)
    elseif r.mode=="post" then say("Posting observation")
    elseif r.mode=="scan" then
        local n=0
        for _,v in ipairs(r.rows) do
            if v.state=="full" then n=n+1 end
            say(("#%d %s / %d levels / own %d / unknown %d / %.1fs"):format(
                v.item,v.state,v.levels or 0,v.own or 0,v.unknown or 0,v.seconds))
        end
        say(n.."/"..#r.ids.." full result sets. Own and unknown count units.")
    else
        local keys={}
        for k in pairs(r.events) do keys[#keys+1]=k end
        table.sort(keys)
        for _,k in ipairs(keys) do say(k.." x"..r.events[k]) end
        if #keys==0 then say("No matching events observed.") end
    end
    if r.note then say(r.note) end
    say(("%s / %.1fs"):format(r.status or "interrupted",r.elapsed or 0))
end
local function finish(status)
    frame:UnregisterAllEvents()
    run.status=status
    if run.mode=="mail" and run.shown==nil and G.ledgerReset then G.ledgerReset() end
    if run.mode=="post" then G.postResult(run,before) before=nil end
    run.elapsed=GetTime()-run.started
    local report=run
    run,pending,partial=nil,nil,nil
    summary(report)
end
local function context()
    if not (AuctionHouseFrame and AuctionHouseFrame:IsShown()) then return "Open the AH." end
    if GoblinQuantFrame and GoblinQuantFrame:IsShown() then return "Close the GQ panel first." end
    if not GetCurrentRegion or GetCurrentRegion()~=3 or UnitFactionGroup("player")~="Horde" then
        return "EU Horde only."
    end
    local zone=GetRealZoneText()
    if zone~="Thunder Bluff" and zone~="Orgrimmar" and zone~="Undercity" then
        return "Use a Horde capital AH."
    end
end
local function integer(x,min)
    return type(x)=="number" and x>=min and x<=9007199254740991 and x==math.floor(x)
end
local function inspect(id)
    local ah=C_AuctionHouse
    if not ah.HasFullCommoditySearchResults(id) then return end
    local count=ah.GetNumCommoditySearchResults(id)
    if not integer(count,0) or count>10000 then return {state="invalid"} end
    local result={state="full",levels=count,own=0,unknown=0,prices={}}
    for i=1,count do
        local v=ah.GetCommoditySearchResultInfo(id,i)
        if not v or not integer(v.unitPrice,1) or not integer(v.quantity,1) then
            return {state="invalid"}
        end
        local own=v.numOwnerItems
        local flag=v.containsOwnerItem
        if own~=nil and (not integer(own,0) or own>v.quantity) then return {state="invalid"} end
        if (flag and (own or 0)==0) or (own==nil and flag~=false)
            or (flag==false and (own or 0)>0) then
            result.unknown=result.unknown+v.quantity
        else
            result.own=result.own+(own or 0)
        end
        -- A complete result set is not proof of executable volume.
        result.prices[i]={price=v.unitPrice,units=v.quantity,own=own,ownerFlag=flag}
    end
    return result
end
local function complete(row)
    row.item=pending
    row.seconds=GetTime()-run.sent
    table.insert(run.rows,row)
    pending,partial=nil,nil
    if #run.rows==#run.ids then finish("finished") return end
    nextAt=GetTime()+1
    deadline=nextAt+12
end
frame:SetScript("OnEvent",function(_,event,id,...)
    if not run then return end
    if run.mode=="post" then
        local lot=_G[lotKey]
        if GetTime()>=deadline then return end
        if event=="AUCTION_HOUSE_AUCTION_CREATED" then
            run.created=run.created+1
            if run.created==1 then
                if integer(id,1) then lot.auction=id end
                deadline=GetTime()+4
            end
        elseif event=="AUCTION_HOUSE_POST_ERROR" then finish("post error") return end
        G.checkOwned(lot)
        return
    end
    if run.mode=="mail" then
        if event=="MAIL_CLOSED" then finish("Closed before reading. Try again.") return end
        if event=="MAIL_SHOW" then mailShown=true end
        if event=="MAIL_INBOX_UPDATE" then mailUpdated=true end
        if mailShown and mailUpdated then nextAt=GetTime()+1 end
        return
    end
    if run.mode=="events" then
        if GetTime()>=deadline then finish("finished") return end
        if event:find("AUCTION") or event:find("COMMODITY") or event:find("MAIL")
            or event:find("INBOX") or event=="PLAYER_MONEY" then
            local args={}
            if id~=nil or select("#",...)>0 then args[1]=type(id) end
            for i=1,math.min(8,select("#",...)) do args[#args+1]=type(select(i,...)) end
            local key=event.."("..table.concat(args,",")..")"
            if run.events[key] or run.keys<20 then
                if not run.events[key] then run.keys=run.keys+1 end
                run.events[key]=(run.events[key] or 0)+1
            end
        end
        return
    end
    if event=="AUCTION_HOUSE_CLOSED" then finish("AH closed") return end
    if not pending or pending~=id or GetTime()>=deadline then return end
    local reason=context()
    if reason then finish(reason) return end
    local ok,row=pcall(inspect,id)
    if not ok then complete({state="read error"})
    elseif row then complete(row)
    else partial=true end
end)
frame:SetScript("OnUpdate",function()
    if not run then return end
    local now=GetTime()
    if run.mode=="post" then
        if now>=deadline then finish(run.created>0 and "observed" or "timeout") end
        return
    end
    if run.mode=="mail" then
        if now>=deadline then finish("No settled inbox update. Retry before opening.") return end
        if not nextAt or now<nextAt then return end
        local ok,result,err=pcall(G.mailRead)
        if not ok then finish("Mailbox read unavailable") return end
        if not result then finish(err) return end
        run.shown,run.total,run.skipped,run.rows=result.shown,result.total,result.skipped,result.rows
        local note,candidate=G.compare(run)
        run.note=note
        if G.ledgerSnapshot then
            local message=G.ledgerSnapshot(run,candidate)
            if message then run.note=message..(candidate and " "..note or "") end
        end
        finish(result.shown<result.total and "Partial inbox" or
               (result.total==0 and "Empty inbox" or "Snapshot complete"))
        return
    end
    if run.mode=="events" then
        if now>=deadline then finish("finished") end
        return
    end
    if now<nextAt then return end
    local reason=context()
    if reason then finish(reason) return end
    if now>=deadline then
        if pending then complete({state=partial and "incomplete" or "timeout"})
        else finish("AH busy") end
        return
    end
    nextAt=now+0.2
    if pending then return end
    local ah=C_AuctionHouse
    local ok,ready=pcall(ah.IsThrottledMessageSystemReady)
    if not ok then finish("AH readiness error") return end
    if not ready then return end
    pending=run.ids[#run.rows+1]
    run.sent=now
    deadline=now+12
    local order=Enum and Enum.AuctionHouseSortOrder and Enum.AuctionHouseSortOrder.Price or 0
    local key={itemID=pending,itemLevel=0,itemSuffix=0,battlePetSpeciesID=0}
    local sent,value=pcall(ah.SendSearchQuery,key,{{sortOrder=order,reverseSort=false}},false)
    if run and (not sent or value==false) then finish("query refused") end
end)
local function command(msg)
    if run then
        if msg=="stop" then finish("stopped") else say("Active. /gqprobe stop") end
        return
    end
    if msg=="last" then
        say("History only. Check current status before acting.")
        summary(_G[logKey] and _G[logKey][#_G[logKey]])
        return
    end
    if version~="1.60.1" or interface~=16001 then say("Unverified client "..version.." / "..build) return end
    if msg=="lot" then
        say(_G[lotKey] and G.describe(_G[lotKey]) or "No tracked lot.")
        return
    end
    if msg=="clear" then
        if G.ledgerReset then G.ledgerReset() end
        _G[lotKey]=nil
        say("Test link cleared. Reports and ledger retained.")
        return
    end
    if msg:match("^track") then G.arm(msg,say) return end
    if msg:match("^post") then
        local lot=_G[lotKey]
        if not lot or lot.state~="buyer" then say("Verify buyer mail first.") return end
        if not (AuctionHouseFrame and AuctionHouseFrame:IsShown()) then say("Open AH first.") return end
        local unit,dep=msg:match("^post (%d+) (%d+)$")
        unit,dep=tonumber(unit),tonumber(dep)
        if not unit or unit<1 or unit*lot.n>5000000 or dep>5000000 then
            say("Usage: /gqprobe post UNIT_COPPER TOTAL_DEPOSIT_COPPER") return
        end
        local ok,gold=pcall(GetMoney)
        if not ok or not integer(gold,0) then say("Gold unavailable.") return end
        local registered,value=pcall(frame.RegisterEvent,frame,"AUCTION_HOUSE_AUCTION_CREATED")
        if not registered or value==false then say("Creation event unavailable.") return end
        pcall(frame.RegisterEvent,frame,"OWNED_AUCTIONS_UPDATED")
        pcall(frame.RegisterEvent,frame,"AUCTION_HOUSE_POST_ERROR")
        begin("post")
        before=gold
        run.created=0
        lot.state,lot.unit,lot.deposit="watching",unit,dep
        deadline=GetTime()+60
        say("Watching for 60s. Manually post only the tracked lot. Wait 4s after posting.")
        return
    end
    if msg=="mail" then
        if MailFrame and MailFrame:IsShown() then say("Close the mailbox first.") return end
        for _,name in ipairs({"GetInboxNumItems","GetInboxHeaderInfo","GetInboxInvoiceInfo","GetInboxItem"}) do
            if type(_G[name])~="function" then say("Missing "..name) return end
        end
        begin("mail")
        mailShown,mailUpdated,nextAt=false,false,nil
        deadline=GetTime()+30
        for _,name in ipairs({"MAIL_SHOW","MAIL_INBOX_UPDATE","MAIL_CLOSED"}) do
            local ok,value=pcall(frame.RegisterEvent,frame,name)
            if not ok or value==false then finish("Missing "..name) return end
        end
        say("Open the mailbox within 30s. Leave it open until the report appears.")
        return
    end
    if msg=="events" then
        if type(frame.RegisterAllEvents)~="function" then say("Event observation unavailable.") return end
        begin("events")
        run.keys=0
        deadline=GetTime()+60
        local ok,registered=pcall(frame.RegisterAllEvents,frame)
        if not ok or registered==false then finish("registration failed") return end
        say("60s event check. Open and close the mailbox. No need to collect anything.")
        return
    end
    if msg=="scan" or msg:match("^scan%s") then
        local ids,seen={},{}
        if msg=="scan" then ids={8170,8831,13755}
        else
            for token in msg:sub(5):gmatch("%S+") do
                local id=tonumber(token)
                if not token:match("^%d+$") or not integer(id,1) or id>2147483647 or seen[id] or #ids>=5 then
                    say("Use 1-5 distinct numeric item IDs.") return
                end
                ids[#ids+1]=id
                seen[id]=true
            end
        end
        if #ids==0 then say("Missing item ID.") return end
        local reason=context()
        if reason then say(reason) return end
        for _,name in ipairs({"IsThrottledMessageSystemReady","SendSearchQuery",
            "HasFullCommoditySearchResults","GetNumCommoditySearchResults","GetCommoditySearchResultInfo"}) do
            if type((C_AuctionHouse or {})[name])~="function" then say("Missing "..name) return end
        end
        begin("scan")
        run.ids=ids
        nextAt=GetTime()
        deadline=nextAt+12
        for _,name in ipairs({"AUCTION_HOUSE_CLOSED","COMMODITY_SEARCH_RESULTS_UPDATED","COMMODITY_SEARCH_RESULTS_ADDED"}) do
            local ok,value=pcall(frame.RegisterEvent,frame,name)
            if not ok or value==false then finish("missing "..name) return end
        end
        say("Scanning. Leave the AH open and avoid other searches.")
        return
    end
    say("/gqprobe track / mail / post / lot / clear / scan / events / last / stop")
end

if integrated then
    G.probe=command
    G.probeBusy=function() return run~=nil end
    G.probeScanning=function() return run and run.mode=="scan" end
else
    SLASH_GOBLINQUANTPROBE1="/gqprobe"
    SlashCmdList.GOBLINQUANTPROBE=command
end
