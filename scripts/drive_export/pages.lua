-- split-mode "student" drops the Answer Key section, "key" keeps only it, "all" keeps everything.
-- Printed R tables are stored as raw HTML; turn them into real Word tables. Other raw HTML is dropped.
local mode = "all"
local function has(b, c) return b.classes and b.classes:includes(c) end
local function is_key(b)
  return b.t == "Header" and b.level <= 2 and (b.identifier == "answer-key" or has(b, "answer-key"))
end
local function raw(b)
  if b.format:match("html") and b.text:match("<table") then
    local t = b.text:gsub("<style.-</style>", "")
    local out = pandoc.List()
    pandoc.read(t, "html"):walk({ Table = function(x) out:insert(x) end })
    return out
  end
  if b.format:match("html") then return {} end
end
-- Give columns with long text more room than columns of numbers.
local function widths(t)
  local n, max = #t.colspecs, {}
  for i = 1, n do max[i] = 6 end
  local function row(r)
    for i, c in ipairs(r.cells) do
      max[i] = math.max(max[i] or 0, #pandoc.utils.stringify(c.contents))
    end
  end
  for _, r in ipairs(t.head.rows) do row(r) end
  for _, b in ipairs(t.bodies) do for _, r in ipairs(b.body) do row(r) end end
  local sum, long = 0, false
  for i = 1, n do
    if max[i] > 40 then long = true end
    max[i] = math.min(math.max(max[i], 22), 80); sum = sum + max[i]
  end
  if not long then return end
  for i = 1, n do t.colspecs[i] = { t.colspecs[i][1], max[i] / sum } end
  return t
end
return {
  { Meta = function(m) if m["split-mode"] then mode = pandoc.utils.stringify(m["split-mode"]) end end },
  { RawBlock = raw, RawInline = function(r) if r.format:match("html") then return {} end end },
  { Table = widths },
  { Pandoc = function(doc)
      if mode == "all" then return doc end
      local out, inkey = {}, false
      for _, b in ipairs(doc.blocks) do
        if is_key(b) then inkey = true
          if mode == "key" then goto next end
        end
        if (mode == "student") ~= inkey then table.insert(out, b) end
        ::next::
      end
      doc.blocks = out
      return doc
    end },
}
