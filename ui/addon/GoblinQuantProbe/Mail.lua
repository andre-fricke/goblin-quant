-- Optional one-shot snapshot. Only expose counts, AH categories and numbers.
local _,G=...
local function amount(n)
    if type(n)=="number" and n>=0 and n<=9007199254740991 and n==math.floor(n) then return n end
end
local function matches(template,subject)
    if type(template)~="string" or type(subject)~="string" then return false end
    local left,right=template:match("^(.-)%%s(.-)$")
    return left and #left+#right>0 and #subject>#left+#right and
        subject:sub(1,#left)==left and (#right==0 or subject:sub(-#right)==right)
end
local function inspect(index,resolve)
    local _,_,_,subject,money,cod,_,count,_,_,_,reply,gm=GetInboxHeaderInfo(index)
    if gm or reply or amount(cod)~=0 or type(subject)~="string" then return end
    local kind,invoiceItem,_,a,b,c,d,e=GetInboxInvoiceInfo(index)
    local invoice=kind=="seller" or kind=="buyer" or kind=="seller_temp_invoice"
    if not invoice then
        if not count or count==0 or money~=0 or reply~=false then return end
        if matches(AUCTION_EXPIRED_MAIL_SUBJECT,subject) then kind="possible expiry"
        elseif matches(AUCTION_REMOVED_MAIL_SUBJECT,subject) then kind="possible cancellation"
        else return end
    end
    local row={kind=kind,money=amount(money),items={}}
    if invoice then
        if kind=="seller" then
            row.nameMatch=G.invoiceMatches(invoiceItem)
            if resolve then row.position=resolve(invoiceItem) end
        end
        -- Observe positions only. Do not assign financial meanings by guesswork.
        row.fields={amount(a),amount(b),amount(c),amount(d),amount(e)}
    end
    if count and count~=0 then
        local found=0
        for slot=1,16 do
            local _,id,_,units,_,_,currency=GetInboxItem(index,slot)
            if amount(id) and id>0 and amount(units) and units>0 and not currency then
                row.items[id]=(row.items[id] or 0)+units
                found=found+1
            end
        end
        if found~=count then row.incomplete=true end
    end
    return row
end
function G.mailRead(resolve)
    local shown,total=GetInboxNumItems()
    if not amount(shown) or not amount(total) or shown>100 or shown>total then
        return nil,"Counts unavailable"
    end
    local report={shown=shown,total=total,rows={},skipped=0}
    for i=1,shown do
        local row=inspect(i,resolve)
        if row then table.insert(report.rows,row) else report.skipped=report.skipped+1 end
    end
    local check,all=GetInboxNumItems()
    if check~=shown or all~=total then return nil,"Inbox changed" end
    return report
end
function G.mailSummary(r,say)
    if r.shown==nil then return end
    say(("%d/%d visible / %d AH candidates / %d skipped"):format(r.shown,r.total,#r.rows,r.skipped))
    for i,row in ipairs(r.rows) do
        if i>6 then say("More entries in local report.") break end
        local items={}
        for id,n in pairs(row.items) do items[#items+1]="#"..id.." x"..n end
        table.sort(items)
        local fields={}
        if row.fields then
            for j=1,5 do fields[j]=tostring(row.fields[j] or "?") end
        end
        local match=""
        if row.nameMatch~=nil then match=row.nameMatch and " / name matches" or " / name differs" end
        say(row.kind..match.." / attached "..(row.money or "?").."c / "..table.concat(items,", "):
            sub(1,90)..(row.incomplete and " REVIEW" or "")..
            (row.fields and " / raw 4-8: "..table.concat(fields,"/") or ""))
    end
    say("Snapshot only. Nothing collected or booked.")
end
