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

function G.evaluate(d, levels, complete)
    if not complete then return nil, "Incomplete price levels. Check again." end
    local available = {}
    for _, r in ipairs(levels) do
        if not integer(r.unitPrice,1,9007199254740991) or not integer(r.quantity,1,2147483647)
           or not integer(r.numOwnerItems or 0,0,r.quantity) then
            return nil, "Invalid price level."
        end
        local own = r.numOwnerItems or 0
        if own == 0 and r.containsOwnerItem then own = r.quantity end
        if r.quantity > own then
            table.insert(available, {price=r.unitPrice, qty=r.quantity-own})
        end
    end
    table.sort(available,function(a,b) return a.price < b.price end)
    local left, cost, top, count = d.qty,0,0,0
    for _, r in ipairs(available) do
        if r.price > d.cap then return nil, "Above limit. Only "..(d.qty-left).." within cap." end
        local n = math.min(left,r.qty)
        left,cost,top,count = left-n,cost+n*r.price,r.price,count+1
        if left == 0 then return {cost=cost,top=top,count=count} end
    end
    return nil, "Insufficient supply. Available "..(d.qty-left).." / "..d.qty.."."
end
