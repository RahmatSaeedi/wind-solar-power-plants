-- theme/table-space.lua — PDF only: keep a short table on one page.
-- Pandoc prints tables as longtables, which may leave one row alone on the
-- next page. Before every top-level table of at most MAX lines (estimated from
-- the text and the column widths) this filter asks for that much free space.
-- Longer tables may still break; tables inside boxes are left alone.
local LINE_CHARS, MAX = 92, 22

local function cell_lines(cell, width)
  local text = pandoc.utils.stringify(cell.contents)
  return math.max(1, math.ceil((utf8.len(text) or #text) / (LINE_CHARS * width)))
end

local function height(tbl)
  local widths = {}
  for i, spec in ipairs(tbl.colspecs) do
    widths[i] = (type(spec[2]) == "number" and spec[2] > 0) and spec[2] or 1 / #tbl.colspecs
  end
  local total = 0
  local function add(rows)
    for _, row in ipairs(rows) do
      local most = 1
      for i, cell in ipairs(row.cells) do
        most = math.max(most, cell_lines(cell, widths[i] or 0.2))
      end
      total = total + most
    end
  end
  add(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do add(body.body) end
  return total + 6                      -- caption (up to two lines) and rules
end

function Pandoc(doc)
  if not FORMAT:match("latex") and not (quarto and quarto.doc.is_format("pdf")) then return nil end
  local out = pandoc.List()
  for _, block in ipairs(doc.blocks) do
    local tbl = block.t == "Table" and block or nil
    -- Quarto wraps a labelled table (or figure) in a FloatRefTarget node
    if block.t == "Div" and block.attributes.__quarto_custom_type == "FloatRefTarget" then
      block:walk({ Table = function(t) tbl = tbl or t end })
    end
    if tbl then
      local lines = height(tbl)
      if lines <= MAX then
        -- a heading directly above the table must move with it
        local at = #out + 1
        while at > 1 and out[at - 1].t == "Header" do
          at = at - 1
          lines = lines + 4
        end
        out:insert(at, pandoc.RawBlock("latex", "\\Needspace{" .. lines .. "\\baselineskip}"))
      end
    end
    out:insert(block)
  end
  doc.blocks = out
  return doc
end
