-- Probe the main dispatcher. MODE and ARG select the next child at task handoff.
local rd, wr = memory.readdword, memory.writedword
local prev, sent, pc, bytes
L.on_frame(function(n)
  local p = rd(0x02140450)
  if p < 0x02150000 or p >= 0x02400000 or rd(p) ~= 0x020fd368 then return end
  local c = rd(p+32)
  local desc = string.format("mode %d next %d args %X %X %X %X",rd(p+4),rd(p+20),
    rd(p+36),rd(p+40),rd(p+44),rd(p+48))
  if c ~= 0 then
    desc = desc .. string.format(" child %X:%X %X %X %X %X %X",c,rd(c),rd(c+4),
      rd(c+32),rd(c+36),rd(c+40),rd(c+44))
  end
  if desc ~= prev then L.log(n .. " " .. desc) end
  prev = desc
  local vm = rd(0x021495c4)
  if VM and vm > 0x02150000 and vm < 0x02400000 and pc ~= rd(vm+0x54) then
    pc = rd(vm+0x54)
    L.log(string.format("%d vm %X base %X pc %X",n,vm,rd(vm),pc))
  end
  if UNLOCK then
      local save = rd(0x0214045c)
      if n%30==0 then L.log(string.format("save %X %X %X",save,rd(save+0xc28),rd(save+0xc34))) end
      for i=0,11 do memory.writebyte(save+0xc28+i,1) end
      for i=0,31 do memory.writebyte(save+0xc34+i,255) end
      if MODE==16 then memory.writebyte(save+0x75b,3) end
      if MODE==15 then memory.writebyte(save+0x7a3,1) end
  end
  if MODE and not sent and c == 0 and rd(p+8) == 0 and n >= (FROM or 0) then
    wr(p+4, MODE)
    wr(p+20, MODE)
    wr(p+40, ARG or 0)
    L.log("Dispatch " .. MODE .. " frame " .. n)
    sent = true
  end
  if TOUCH and n == (AT or 200) then L.press(TOUCH,6) end
  if ACTOR and (not c or c==0) then memory.writeword(rd(0x0214045c)+0x76,ACTOR) end
  if ACTOR and c~=0 and rd(p+4)==29 and rd(c+32)<=2 then wr(c+0x80,ACTOR) end
  if NEXT and sent and rd(p+4)~=MODE and c==0 then
    wr(p+4,NEXT)
    wr(p+20,NEXT)
    NEXT=nil
  end
  if TAPS and TAPS[n] then L.press(TAPS[n],6) end
  if DIFF and c~=0 and (n==DIFF or n==UNTIL) then
    local start = SAVE and rd(0x0214045c) or c
    local s = {}
    for i=0,(SIZE or 0x500) do
      s[i]=memory.readbyte(start+i)
      if bytes and s[i]~=bytes[i] then
        L.log(string.format("+%x %02X->%02X",i,bytes[i],s[i]))
      end
    end
    bytes=s
  end
  if STAGE and c ~= 0 and rd(p+4)==29 and rd(c+32)==9 then
    if MOVE then
      wr(c+0xe8,MOVE)
      wr(c+0xec,MOVE)
    end
    wr(c+32,STAGE)
    STAGE=nil
  end
  if REPEAT and n >= REPEAT and n%55==0 then L.press("t16,168",6) end
  if AGAIN and n == (AT or 200)+65 then L.press(AGAIN,6) end
  if c ~= 0 and WATCH and n%60==0 then
    local s = ""
    for i=WATCH,WATCH+64,4 do s=s..string.format(" %X",rd(c+i)) end
    L.log(n .. " watch " .. s)
  end
end)
