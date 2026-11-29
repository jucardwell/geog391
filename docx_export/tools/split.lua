-- split-mode "student": drop the Answer Key section; "key": keep only it; "all": keep everything
local mode = "all"
function Meta(m)
  if m["split-mode"] then mode = pandoc.utils.stringify(m["split-mode"]) end
end
local function is_key(b)
  return b.t == "Header" and b.level <= 2 and (b.identifier == "answer-key" or b.classes:includes("answer-key"))
end
function Pandoc(doc)
  if mode == "all" then return doc end
  local out, inkey = {}, false
  for _, b in ipairs(doc.blocks) do
    if is_key(b) then inkey = true end
    if b.t == "RawBlock" and b.format == "html" then
      -- skip
    elseif (mode == "student" and not inkey) or (mode == "key" and inkey) then
      table.insert(out, b)
    end
  end
  doc.blocks = out
  return doc
end
return { { Meta = Meta }, { Pandoc = Pandoc } }
