#!/usr/bin/env ruby
# frozen_string_literal: true

# 发布流程：清洗 → 导入 → 导出
#
# 1. 从 pipeline 的 CSV 输出生成干净版 JSON（language_sentences_clean.json）
# 2. 导入到 classic_quotes.db（自动清理 old 人民日报数据，导入前自动备份库）
# 3. 从 DB 导出全量 JSON（exported_quotes.json）
#
# 用法:
#   ruby publish.rb                                  # 自动找 pipeline 项目目录
#   MZD_PIPELINE_DIR=/path/to/毛主席语录扩展版 ruby publish.rb
#   ruby publish.rb --pipeline-dir=/path/to/毛主席语录扩展版
#   ruby publish.rb --allow-label-loss               # 明知会清掉库里的分类标签也继续
#
# pipeline 项目目录查找顺序（不再写死）:
#   1. --pipeline-dir=PATH
#   2. 环境变量 MZD_PIPELINE_DIR
#   3. ~/Programming/Project/毛主席语录扩展版
#   4. ~/Desktop/毛主席语录扩展版
#
# ⚠️ 第 2 步是破坏性导入（先 DELETE 该 collection 再插入），所以脚本会：
#    a) 自动把库备份成 data/classic_quotes.db.bak-<时间戳>；
#    b) 导入前过一道「标签闸」——pipeline 产出的 clean JSON 里 categories 恒为空，
#       而分类是后续 merge_db.py 补进库的，所以「先分类、后重跑 publish」会把整批标签清掉。
#       检测到这种损失会**中止**，除非显式加 --allow-label-loss（见 docs/数据流向总览.md §5.12）。

require "json"
require "open3"
require "pathname"
require "fileutils"

ROOT = Pathname.new(__dir__)
DB_PATH = ROOT / "data" / "classic_quotes.db"
OUTPUT = ROOT / "output" / "exported_quotes.json"

PIPELINE_DIR_CANDIDATES = [
  Pathname.new(Dir.home) / "Programming" / "Project" / "毛主席语录扩展版",
  Pathname.new(Dir.home) / "Desktop" / "毛主席语录扩展版",
].freeze

# ── 命令行开关 ──
ALLOW_LABEL_LOSS = !ARGV.delete("--allow-label-loss").nil?
PIPELINE_ARG = ARGV.find { |a| a.start_with?("--pipeline-dir") }
ARGV.reject! { |a| a == PIPELINE_ARG } if PIPELINE_ARG

def resolve_pipeline_dir
  from_arg = PIPELINE_ARG&.split("=", 2)&.last
  return Pathname.new(from_arg).expand_path if from_arg && !from_arg.empty?

  from_env = ENV["MZD_PIPELINE_DIR"]
  return Pathname.new(from_env).expand_path if from_env && !from_env.empty?

  hit = PIPELINE_DIR_CANDIDATES.find(&:directory?)
  return hit if hit

  tried = PIPELINE_DIR_CANDIDATES.join("、")
  abort "错误：找不到「毛主席语录扩展版」项目目录（试过 #{tried}）。\n" \
        "      请用 --pipeline-dir=… 或环境变量 MZD_PIPELINE_DIR 指定。"
end

PIPELINE_DIR = resolve_pipeline_dir
CLEAN_JSON = PIPELINE_DIR / "products" / "language_sentences_clean.json"

def step(label, &block)
  print " #{label}… "
  $stdout.flush
  block.call
  puts "OK"
end

def run_script(script_path)
  out, err, status = Open3.capture3("python3", script_path.to_s, chdir: ROOT.to_s)
  unless status.success?
    $stderr.puts err
    raise "#{script_path} 执行失败"
  end
  out
end

def run_python_code(code)
  out, err, status = Open3.capture3("python3", "-c", code, chdir: ROOT.to_s)
  unless status.success?
    $stderr.puts err
    raise "Python 代码执行失败"
  end
  out
end

def backup_db!
  unless DB_PATH.exist?
    puts " (库不存在，跳过备份)"
    return nil
  end
  stamp = Time.now.strftime("%Y%m%d-%H%M%S")
  backup = DB_PATH.sub_ext(".db.bak-#{stamp}")
  FileUtils.cp(DB_PATH.to_s, backup.to_s, preserve: true)
  backup
end

# 「标签闸」：算出这次导入会把库里多少条已有标签清空。
# 用 python3 走 sqlite3（本机没有 ruby 的 sqlite3 gem，但 python 有）。
def label_loss_report(clean_json, db_path)
  code = <<~PY
    import json, sqlite3
    clean = json.load(open(#{clean_json.to_json}, encoding="utf-8"))["quotes"]
    conn = sqlite3.connect(#{db_path.to_json})
    conn.row_factory = sqlite3.Row
    loss, examples, rows_seen = {}, {}, 0
    for q in clean:
        row = conn.execute(
            "select categories, tags from quotes where id = ?", (q["id"],)
        ).fetchone()
        if row is None:
            continue
        rows_seen += 1
        for f in ("categories", "tags"):
            dbv = (row[f] or "").strip()
            inv = json.dumps(q.get(f) or [], ensure_ascii=False).replace(" ", "")
            if dbv not in ("", "[]") and inv in ("[]", ""):
                loss[f] = loss.get(f, 0) + 1
                examples.setdefault(f, q["id"])
    print(json.dumps(
        {"loss": loss, "examples": examples,
         "incoming": len(clean), "matched": rows_seen},
        ensure_ascii=False,
    ))
  PY
  JSON.parse(run_python_code(code).strip)
end

puts ""
puts "=" * 50
puts " 毛主席语录 · 发布流程"
puts "=" * 50
puts " pipeline 目录: #{PIPELINE_DIR}"
puts ""

# ── Step 0：备份（导入是破坏性的） ──
step("0/3  备份数据库") do
  backup = backup_db!
  puts "→ #{backup}" if backup
end

# ── Step 1：生成 clean JSON ──
step("1/3  生成 clean JSON") do
  run_script(ROOT / "debug" / "export_clean_json.py")
  raise "clean JSON 未生成（#{CLEAN_JSON}）" unless CLEAN_JSON.exist?
end

# ── Step 2：导入 DB ──
step("2/3  导入前标签闸") do
  report = label_loss_report(CLEAN_JSON, DB_PATH)
  loss = report["loss"]
  puts "(待导入 #{report['incoming']} 条，库中已存在 #{report['matched']} 条)"
  if loss.empty?
    puts " → 不会清掉任何已有标签"
  else
    puts ""
    loss.each do |field, n|
      puts " ⚠️  #{field}：库里有值、导入文件为空 → #{n} 条（例 #{report['examples'][field]}）"
    end
    unless ALLOW_LABEL_LOSS
      abort <<~MSG

        ✗ 已中止：这次导入会清掉库里的分类/标签。
          原因：pipeline 的 clean JSON 里 categories 恒为空，而分类由 merge_db.py 后续补入，
                本脚本第 2 步是 DELETE + INSERT，所以「先分类、后重跑 publish」必丢标签。
          怎么办：
            · 若这次只想刷新正文/日期，别用本脚本，先想清楚要不要保留标签；
            · 确实要清掉标签，就加 --allow-label-loss 显式放行；
            · 放行前建议先 merge_db.py 把标签导出留档。
          详见 docs/数据流向总览.md §5.12。
      MSG
    end
    puts " （已显式指定 --allow-label-loss，继续）"
  end
end

step("2/3  导入 DB（自动清理旧人民日报数据）") do
  code = <<~PY
    import sys, os, logging
    sys.path.insert(0, ".")
    logging.basicConfig(level=logging.INFO)
    from db_io._importer import import_from_json
    import_from_json(#{CLEAN_JSON.to_json}, #{DB_PATH.to_json}, skip_collections=[])
  PY
  run_python_code(code)
end

# ── Step 3：导出全量 JSON ──
step("3/3  导出全量 JSON") do
  code = <<~PY
    import sys, os, logging
    sys.path.insert(0, ".")
    logging.basicConfig(level=logging.INFO)
    from db_io._exporter import export_to_json
    export_to_json(#{DB_PATH.to_json}, #{OUTPUT.to_json})
  PY
  run_python_code(code)
end

puts ""
puts "=" * 50
puts " ✅  发布完成"
puts "=" * 50
puts ""
puts "   输出: #{OUTPUT}"
puts ""
