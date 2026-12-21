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
    local body,hash=text:match("^%s*(GQ[234]:eu%-2%-113:[%d:,]+):(%d+)%s*$")
    if not body then return nil,"Paste a GoblinQuant EU PvP Horde code." end
    local sum=0
    for i=1,#body do sum=(31*sum+body:byte(i))%65521 end
    if sum~=tonumber(hash) then return nil,"Incomplete code. Copy again." end
    local s,c,e,entries=body:match("^GQ[234]:eu%-2%-113:(%d+):(%d+):(%d+):(.+)$")
    s,c,e=tonumber(s),tonumber(c),tonumber(e)
    if not now or not s or s>c or c>now or e<=c or e>c+600 or e>s+5400 or now>=e then
        return nil,"Expired or invalid time. Copy a fresh code."
    end
    local decision
    if body:sub(1,3)=="GQ4" then
        decision,entries=entries:match("^(%d+):(.+)$")
        if not integer(tonumber(decision),1,9007199254740991) then return nil,"Invalid decision." end
    end
    local list,seen={},{}
    for row in (entries..","):gmatch("([^,]*),") do
        local modern=body:sub(1,3)~="GQ2"
        local i,q,p,t,a,r,v
        if modern then
            i,q,p,t,a,r,v=row:match("^(%d+):(%d+):(%d+):(%d+):(%d+):(%d+):(%d+)$")
            a,r,v=tonumber(a),tonumber(r),tonumber(v)
        else
            i,q,p,t=row:match("^(%d+):(%d+):(%d+):(%d+)$")
            r,v=1,0
        end
        i,q,p,t=tonumber(i),tonumber(q),tonumber(p),tonumber(t)
        local limit=modern and 5000000 or 100000
        if not integer(i,1,2147483647) or not integer(q,1,100000) or not integer(p,1,limit)
            or not integer(t,1,2*limit) or p*q>limit or seen[i] or #list>=(modern and 24 or 256)
            or (modern and not integer(a,1,p)) or not integer(r,0,1) or not integer(v,0,1000000000) then
            return nil,"Invalid list entry."
        end
        seen[i]=true
        list[#list+1]={decision=decision,item=i,qty=q,cap=p,target=t,ask=a,risk=r,rate=v,expires=e}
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

G.defaults={reserve=20,limit=10,risky=5,roi=20,fee=5}
function G.settings(s)
    if type(s)~="table" then return false end
    for key in pairs(G.defaults) do
        if not integer(s[key],0,key=="roi" and 999 or 100) then return false end
    end
    return s.risky<=s.limit
end

-- Price tiers are independent opportunities. Within one item, higher prices
-- always score lower, so selecting a tier never jumps over a cheaper one.
function G.allocate(list,gold,s)
    assert(G.settings(s))
    local remaining=math.floor(gold*(100-s.reserve)/100)
    local reserve=gold-remaining
    local tiers={}
    for index,d in ipairs(list) do
        d.quote=nil
        d.live=nil
        d.why=d.excluded and "Excluded" or nil
        local risky=d.risk~=0
        d.limit=math.floor(gold*(risky and s.risky or s.limit)/100)
        d.net=d.target and math.floor(d.target*(100-s.fee)/100)
        if d.book then
            local eligible=false
            for _,r in ipairs(d.book) do
                local own=r.numOwnerItems or 0
                if own==0 and r.containsOwnerItem then own=r.quantity end
                if own<r.quantity then
                    local price=r.unitPrice
                    d.live=math.min(d.live or price,price)
                    if not d.excluded and price<=d.cap and d.net and
                        (d.net-price)*100>=s.roi*price then
                        local speed=math.min(1,(d.rate or 0)*24/(1000*d.qty))
                        local score=(d.net-price)/price*(0.5+0.5*speed)*(risky and 0.5 or 1)
                        tiers[#tiers+1]={index=index,p=price,n=r.quantity-own,score=score}
                        eligible=true
                    end
                end
            end
            if not d.excluded and not eligible then
                d.why=not d.live and "No supply" or d.live>d.cap and "Above limit"
                    or not d.net and "New code" or "Low ROI"
            end
        end
    end
    table.sort(tiers,function(a,b)
        if a.score~=b.score then return a.score>b.score end
        if a.index~=b.index then return a.index<b.index end
        return a.p<b.p
    end)
    local profit=0
    for _,tier in ipairs(tiers) do
        local d=list[tier.index]
        local q=d.quote or {cost=0,n=0,count=0,at=d.at}
        local room=d.limit-q.cost
        local take=math.min(tier.n,d.qty-q.n,math.floor(math.min(room,remaining)/tier.p))
        if take>0 then
            q.n=q.n+take
            q.cost=q.cost+take*tier.p
            q.count=q.count+1
            q.top=tier.p
            remaining=remaining-take*tier.p
            profit=profit+take*(d.net-tier.p)
            q.profit=q.n*d.net-q.cost
            q.roi=math.floor(q.profit*100/q.cost)
            q.hours=(d.rate or 0)>0 and math.ceil(q.n*1000/d.rate) or nil
            d.quote=q
        end
        if q.n<d.qty and take<tier.n then
            d.why=room<=remaining+take*tier.p and (d.risk==0 and "Item cap" or "Risk cap") or "Budget"
        end
    end
    return {reserve=reserve,spent=gold-reserve-remaining,remaining=remaining,profit=profit}
end
