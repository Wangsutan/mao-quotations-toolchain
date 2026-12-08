#!/usr/bin/env ruby
# frozen_string_literal: true

# 更新人民日报刊载语录到 classic_quotes.db
#
# 用法:
#   ruby update_rmrb.rb input/quotes_export.json
#
# 步骤:
#   1. 删除 classic_quotes.db 中旧的"人民日报刊载"语录
#   2. 导入新 JSON（来自管线 rust_quote_converter 的产出）
#   3. 导出完整数据集到 output/exported_quotes.json
#
# 注意: 导入前请确认 JSON 文件只包含"人民日报刊载"collection，
#       不含经典语录和 Capital I（它们不会被本脚本改动）。

require "json"
require "sqlite3"
require "fileutils"
require "open3"

SCRIPT_DIR = __dir__
DB_PATH = File.join(SCRIPT_DIR, "data", "classic_quotes.db")

# ── 参数检查 ──────────────────────────────────
if ARGV.empty?
  puts "❌ 用法: ruby update_rmrb.rb <quotes_export.json>"
  puts "   例: ruby update_rmrb.rb input/quotes_export.json"
  exit 1
end

input_file = File.expand_path(ARGV[0])

unless File.exist?(input_file)
  puts "❌ 文件不存在: #{input_file}"
  exit 1
end

unless File.exist?(DB_PATH)
  puts "❌ 数据库不存在: #{DB_PATH}"
  exit 1
end

puts "📥 输入: #{input_file}"
puts "🗄️  数据库: #{DB_PATH}"
puts ""

# ── 步骤 1：删除旧数据 ────────────────────────
puts "⏳ 删除旧的「人民日报刊载」语录..."

db = SQLite3::Database.new(DB_PATH)
old_count = db.get_first_value(
  "SELECT COUNT(*) FROM quotes WHERE json_extract(collection, '$[0]') = ?",
  ["人民日报刊载的《毛主席语录》"]
)
db.execute(
  "DELETE FROM quotes WHERE json_extract(collection, '$[0]') = ?",
  ["人民日报刊载的《毛主席语录》"]
)
puts "✅ 已删除 #{old_count} 条旧记录"
db.close

# ── 步骤 2：导入新数据 ────────────────────────
puts "⏳ 导入新语录..."
stdout, stderr, status = Open3.capture3(
  "python3", "-m", "db_io", "--mode", "import",
  "--input", input_file,
  chdir: SCRIPT_DIR
)
puts stdout
if stderr && !stderr.empty?
  $stderr.puts stderr
end
unless status.success?
  puts "❌ 导入失败"
  exit 1
end

# ── 步骤 3：导出完整数据集 ────────────────────
puts "⏳ 导出完整数据集..."
stdout, stderr, status = Open3.capture3(
  "python3", "-m", "db_io", "--mode", "export",
  chdir: SCRIPT_DIR
)
puts stdout
if stderr && !stderr.empty?
  $stderr.puts stderr
end
unless status.success?
  puts "❌ 导出失败"
  exit 1
end

# ── 结果验证 ────────────────────────────────
puts "=== 导入后数据分布 ==="
db = SQLite3::Database.new(DB_PATH)
rows = db.execute("SELECT json_extract(collection, '$[0]'), COUNT(*) FROM quotes GROUP BY collection ORDER BY COUNT(*) DESC")
rows.each { |col, count| puts "  #{col}: #{count}" }
db.close

puts ""
puts "✅ 完成！output/exported_quotes.json 已更新。"
