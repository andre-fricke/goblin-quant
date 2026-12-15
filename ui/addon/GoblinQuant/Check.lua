local _, G = ...
local function integer(x, min, max)
    return type(x) == "number" and x >= min and x <= max and x == math.floor(x)
end

function G.parse(text, now)
    if type(text) ~= "string" or #text > 128 then return nil, "Invalid code length." end
    local body, check = text:match("^%s*(GQ1:eu%-2%-113:[%d:]+):(%d+)%s*$")
    if not body then return nil, "Expected GQ1 for EU PvP Horde." end
    local sum = 0
    for i = 1, #body do sum = (sum*31 + body:byte(i)) % 65521 end
    if sum ~= tonumber(check) then return nil, "Incomplete code. Copy again." end
    local s, c, e, i, q, p = body:match("^GQ1:eu%-2%-113:(%d+):(%d+):(%d+):(%d+):(%d+):(%d+)$")
    s,c,e,i,q,p = tonumber(s),tonumber(c),tonumber(e),tonumber(i),tonumber(q),tonumber(p)
    if not integer(i,1,2147483647) or not integer(q,1,100000) or not integer(p,1,100000)
        or p*q > 100000 then return nil, "Invalid item, quantity or limit." end
    if not now or s > c or c > now or e <= c or e > c+600 or e > s+5400 or now >= e then
        return nil, "Expired or invalid time. Copy a fresh code."
    end
    return {item=i, qty=q, cap=p, expires=e}
end

function G.list(text,now)
    if type(text)~="string" or #text>10000 then return nil,"Code too long." end
    if text:match("^%s*GQ1:") then
        local d,err=G.parse(text,now)
        if not d then return nil,err end
        return {d}
    end
    local body,hash=text:match("^%s*(GQ2:eu%-2%-113:[%d:,]+):(%d+)%s*$")
    if not body then return nil,"Paste a GoblinQuant EU PvP Horde code." end
    local sum=0
    for i=1,#body do sum=(31*sum+body:byte(i))%65521 end
    if sum~=tonumber(hash) then return nil,"Incomplete code. Copy again." end
    local s,c,e,entries=body:match("^GQ2:eu%-2%-113:(%d+):(%d+):(%d+):(.+)$")
    s,c,e=tonumber(s),tonumber(c),tonumber(e)
    if not now or not s or s>c or c>now or e<=c or e>c+600 or e>s+5400 or now>=e then
        return nil,"Expired or invalid time. Copy a fresh code."
    end
    local list,seen={},{}
    for row in (entries..","):gmatch("([^,]*),") do
        local i,q,p,t=row:match("^(%d+):(%d+):(%d+):(%d+)$")
        i,q,p,t=tonumber(i),tonumber(q),tonumber(p),tonumber(t)
        if not integer(i,1,2147483647) or not integer(q,1,100000) or not integer(p,1,100000)
            or not integer(t,1,200000) or p*q>100000 or seen[i] or #list>=256 then
            return nil,"Invalid list entry."
        end
        seen[i]=true
        list[#list+1]={item=i,qty=q,cap=p,target=t,expires=e}
    end
    return list
end

function G.evaluate(d,levels,complete,budget)
    if not complete then return nil,"Incomplete" end
    local book={}
    for _,r in ipairs(levels) do
        if not integer(r.unitPrice,1,9007199254740991) or not integer(r.quantity,1,2147483647)
           or not integer(r.numOwnerItems or 0,0,r.quantity) then return nil,"Invalid data" end
        local own=r.numOwnerItems or 0
        if own==0 and r.containsOwnerItem then own=r.quantity end
        if r.quantity>own then book[#book+1]={p=r.unitPrice,q=r.quantity-own} end
    end
    table.sort(book,function(a,b) return a.p<b.p end)
    local n,cost,top,count=0,0,0,0
    local reason="Low supply"
    for _,r in ipairs(book) do
        if r.p>d.cap then reason="Above limit" break end
        local wanted=math.min(d.qty-n,r.q)
        local take=math.min(wanted,math.floor((budget-cost)/r.p))
        if take>0 then
            n,cost,top,count=n+take,cost+take*r.p,r.p,count+1
        end
        if n==d.qty then reason="Within limit" break end
        if take<wanted then reason="Gold limit" break end
    end
    if n==0 then return nil,reason end
    local profit=d.target and math.floor(d.target*95/100)*n-cost
    return {n=n,cost=cost,top=top,count=count,reason=reason,profit=profit,
            roi=profit and math.floor(profit*100/cost)}
end
