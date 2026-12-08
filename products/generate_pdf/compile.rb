#!/usr/bin/env ruby
# frozen_string_literal: true

# compile.rb — 用 XeLaTeX 编译 selected_quotes.tex 生成 PDF
#
# 依赖: 任意带 xelatex 的 TeX 发行版（TeX Live 等）
#
# 用法:
#   ruby compile.rb                     # 自动找 xelatex（PATH → 常见 TeX Live 目录）
#   XELATEX=/opt/texlive/bin/xelatex ruby compile.rb
#   ruby compile.rb --xelatex=/opt/texlive/bin/xelatex
#   ruby compile.rb -f somefile.tex
#   ruby compile.rb --clean             # 只删除编译中间文件
#
# xelatex 查找顺序（不再写死任何绝对路径）:
#   1. --xelatex=PATH 参数
#   2. 环境变量 XELATEX
#   3. PATH 里的 xelatex
#   4. 常见 TeX Live / MacTeX 安装位置（含 ~/texlive/*/bin/*/xelatex 通配）

require "rbconfig"

TEX_DIR = __dir__

# 常见安装位置（按顺序尝试；~ 展开是本机家目录）
XELATEX_CANDIDATES = [
  "/usr/bin/xelatex",
  "/usr/local/bin/xelatex",
  "/Library/TeX/texbin/xelatex",
  "/opt/homebrew/bin/xelatex",
  "/usr/local/texlive/*/bin/*/xelatex",
  "/opt/texlive/*/bin/*/xelatex",
  File.join(Dir.home, "texlive", "*", "bin", "*", "xelatex"),
].freeze

def which(cmd)
  exts = RbConfig::CONFIG["host_os"] =~ /mswin|mingw|cygwin/i ? [".exe", ".bat", ".cmd", ""] : [""]
  ENV.fetch("PATH", "").split(File::PATH_SEPARATOR).each do |dir|
    exts.each do |ext|
      candidate = File.join(dir, cmd + ext)
      return candidate if File.file?(candidate) && File.executable?(candidate)
    end
  end
  nil
end

def find_xelatex(explicit = nil)
  return explicit if explicit && !explicit.empty?

  from_env = ENV["XELATEX"]
  return from_env if from_env && !from_env.empty?

  on_path = which("xelatex")
  return on_path if on_path

  XELATEX_CANDIDATES.each do |pattern|
    Dir.glob(pattern).sort.each { |hit| return hit if File.executable?(hit) }
  end
  nil
end

def compile(xelatex, tex_file)
  tex_path = File.join(TEX_DIR, tex_file)
  unless File.exist?(tex_path)
    warn "错误：找不到 #{tex_path}"
    exit 1
  end

  # 切换到项目目录执行（字体用相对路径 fonts/ 引用）
  Dir.chdir(TEX_DIR) do
    cmd = %Q["#{xelatex}" -interaction=nonstopmode "#{tex_file}"]
    puts ">> #{cmd}"
    success = system(cmd)

    # 两次编译确保交叉引用（这里主要是为了目录/页码一致性）
    if success
      puts ">> 第二次编译..."
      system(cmd)
    end
    success
  end
end

def clean(tex_file)
  base = tex_file.sub(/\.tex\z/, "")
  Dir.chdir(TEX_DIR) do
    %w[.aux .log .out .synctex.gz .toc].each do |ext|
      f = "#{base}#{ext}"
      if File.exist?(f)
        File.delete(f)
        puts "  删除 #{f}"
      end
    end
  end
end

# --- 主流程 ---
tex_file = "selected_quotes.tex"
clean_mode = false
xelatex_arg = nil

args = ARGV.dup
until args.empty?
  case (arg = args.shift)
  when "-f", "--file"
    tex_file = args.shift || tex_file
  when "--xelatex"
    xelatex_arg = args.shift
  when /\A--xelatex=(.+)\z/
    xelatex_arg = Regexp.last_match(1)
  when "--clean"
    clean_mode = true
  when "-h", "--help"
    puts "用法: ruby compile.rb [选项]"
    puts "  -f, --file FILE      指定 tex 文件 (默认: selected_quotes.tex)"
    puts "  --xelatex PATH       指定 xelatex（也可用环境变量 XELATEX）"
    puts "  --clean              删除编译中间文件"
    puts "  -h, --help           显示此帮助"
    exit 0
  else
    tex_file = arg
  end
end

if clean_mode
  clean(tex_file)
else
  xelatex = find_xelatex(xelatex_arg)
  unless xelatex
    warn "错误：找不到 xelatex。请安装 TeX Live，或用 XELATEX=/path/to/xelatex 指定。"
    exit 1
  end
  puts "使用 xelatex: #{xelatex}"
  unless compile(xelatex, tex_file)
    warn "编译失败。请查看 #{tex_file.sub(/\.tex\z/, '')}.log"
    exit 1
  end
end
