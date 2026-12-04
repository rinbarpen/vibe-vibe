-- Convert supported LaTeX citations/figure references to explicit Word handoff markers.
-- The VBA step is mandatory; these markers are not an approved final document.
local has_citations = false
local ids = {}
local refs = {}
local raw_ids = {}
local function key(raw)
  if not raw:match('^[%a][%w_]*$') or #raw > 32 then
    error('Word field ID must start with a letter and contain only letters, digits or underscore (max 32): ' .. raw)
  end
  return raw
end
function Cite(c)
  if #c.citations ~= 1 then error('Only single-source citations are supported; expand grouped citations explicitly') end
  local item = c.citations[1]
  if #item.prefix > 0 or #item.suffix > 0 or tostring(item.mode) ~= 'NormalCitation' then
    error('Citation prefixes, suffixes and nonstandard citation modes require manual Word handling')
  end
  has_citations = true
  return pandoc.Str('[[FUND_CITE:' .. key(item.id) .. ']]')
end
local function figurekey(raw)
  if not raw:match('^[%a][%w_:%.%-]*$') then error('Unsupported figure/table label: ' .. raw) end
  local normalized = raw:gsub('[:%.%-]', '_')
  key(normalized)
  if raw_ids[normalized] and raw_ids[normalized] ~= raw then error('Figure labels collide after normalization: ' .. raw) end
  raw_ids[normalized] = raw
  return normalized
end
function Link(el)
  local typ = el.attributes['reference-type']
  if typ then
    if typ ~= 'ref' then error('Unsupported reference type: ' .. typ) end
    local id = figurekey(el.attributes['reference'] or '')
    refs[id] = true
    return pandoc.Str('[[FUND_REF:' .. id .. ']]')
  end
end
function Para(el)
  if #el.content == 1 and el.content[1].t == 'Image' then
    local im = el.content[1]
    if im.identifier and im.identifier ~= '' then
      local id = figurekey(im.identifier)
      if ids[id] then error('Duplicate figure ID: ' .. id) end
      ids[id] = true
      local caption = pandoc.List({pandoc.Str('图 '), pandoc.Str('[[FUND_FIG:' .. id .. ']]'), pandoc.Str('：')})
      caption:extend(im.caption)
      -- Clear Pandoc's figure trigger to avoid a duplicate static caption;
      -- keep alternative text and insert exactly one managed caption below.
      im.title = ''
      return {pandoc.Para({im}), pandoc.Para(caption)}
    end
  end
end
function Div(el)
  if el.identifier and el.identifier ~= '' and #el.content == 1 and el.content[1].t == 'Table' then
    local id = figurekey(el.identifier)
    if ids[id] then error('Duplicate figure/table ID: ' .. id) end
    ids[id] = true
    local tbl = el.content[1]
    local caption = pandoc.List({pandoc.Str('表 '), pandoc.Str('[[FUND_TABLE:' .. id .. ']]'), pandoc.Str('：')})
    -- Pandoc 2.x exposes table.caption as inlines. Fail explicitly on other
    -- shapes instead of silently dropping captions.
    if type(tbl.caption) ~= 'table' or tbl.caption.long then error('Unsupported Pandoc table caption format') end
    caption:extend(tbl.caption)
    tbl.caption = pandoc.List()
    return {pandoc.Para(caption), tbl}
  end
end
function Pandoc(doc)
  for id in pairs(refs) do
    if not ids[id] then error('Reference has no supported figure/table label: ' .. id .. '; equations require manual Word handling') end
  end
  if has_citations then doc.blocks:insert(pandoc.Para({pandoc.Str('[[FUND_BIB]]')})) end
  return doc
end

-- Pandoc's DOCX writer can discard CSS color. Emit an actual Word color run
-- for explicitly red placeholders rather than claiming a colored draft.
function Span(el)
  if el.attributes['style'] == 'color: red' then
    local content = pandoc.utils.stringify(el.content)
    if not (content:match('^【待补充') or content:match('^%[待补充')) then
      error('Red text must start with 【待补充 or [待补充 so the missing item is explicit')
    end
    for _, item in ipairs(el.content) do
      if item.t ~= 'Str' and item.t ~= 'Space' and item.t ~= 'SoftBreak' then
        error('Red placeholder must be plain text; handle nested formatting separately')
      end
    end
    local escaped = content:gsub('&', '&amp;'):gsub('<', '&lt;'):gsub('>', '&gt;')
    return pandoc.RawInline('openxml', '<w:r><w:rPr><w:color w:val="FF0000"/></w:rPr><w:t xml:space="preserve">' .. escaped .. '</w:t></w:r>')
  end
end
