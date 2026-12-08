use chrono::NaiveDate;
use clap::Parser;
use rayon::prelude::*;
use regex::Regex;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;

/// 分析爬虫日志，找出网页获取失败的日期
#[derive(Parser, Debug)]
#[command(author, version, about, long_about = None)]
struct Args {
    /// 日志文件所在目录路径
    #[arg(short, long, default_value = ".")]
    dir: PathBuf,

    /// 是否输出详细失败日期列表
    #[arg(short, long, default_value_t = false)]
    verbose: bool,
}

fn main() -> anyhow::Result<()> {
    let args = Args::parse();

    // 获取绝对路径
    let abs_dir = args.dir.canonicalize()?;
    println!("📁 分析目录: {}", abs_dir.display());

    // 收集所有日志文件
    let log_files = collect_log_files(&abs_dir)?;
    println!("🔍 找到 {} 个日志文件:", log_files.len());
    for file in &log_files {
        println!("   📄 {}", file.display());
    }
    println!();

    // 并行解析，收集所有网页获取失败的日期（尝试3次都失败）
    let failed_dates = Arc::new(parking_lot::Mutex::new(HashSet::new()));
    let file_stats = Arc::new(parking_lot::Mutex::new(Vec::new()));

    log_files.par_iter().for_each(|file| {
        if let Ok((failed, file_path)) = parse_log_file(file) {
            let mut f = failed_dates.lock();
            for date in &failed {
                f.insert(date.clone());
            }
            drop(f);

            let mut stats = file_stats.lock();
            stats.push((file_path, failed));
        }
    });

    let failed_dates = failed_dates.lock().clone();
    let file_stats = file_stats.lock().clone();

    // 排序
    let mut sorted: Vec<String> = failed_dates.into_iter().collect();
    sorted.sort();

    println!("📊 统计结果:");
    println!("  网页获取完全失败总天数: {}", sorted.len());
    println!();

    // 按文件统计失败情况
    println!("📄 各日志文件失败统计:");
    for (file_path, failed) in &file_stats {
        if !failed.is_empty() {
            let file_name = file_path.file_name().unwrap_or_default().to_string_lossy();
            let mut failed_sorted = failed.clone();
            failed_sorted.sort();
            println!("  📄 {} (失败 {} 天)", file_name, failed_sorted.len());
            if args.verbose {
                for date in &failed_sorted {
                    let url = format!(
                        "https://cn.govopendata.com/renminribao/{}/{}/{}/",
                        &date[0..4],
                        &date[5..7],
                        &date[8..10]
                    );
                    println!("     - {} -> {}", date, url);
                }
            }
        } else {
            let file_name = file_path.file_name().unwrap_or_default().to_string_lossy();
            println!("  📄 {} (无失败)", file_name);
        }
    }
    println!();

    // 失败区间
    let intervals = find_missing_intervals(&sorted);
    println!("📉 完全失败区间 (共 {} 段):", intervals.len());
    for (i, (start, end, count)) in intervals.iter().enumerate() {
        if start == end {
            println!("  {}. {} (失败 1 天)", i + 1, start);
        } else {
            println!("  {}. {} 至 {} (失败 {} 天)", i + 1, start, end, count);
        }
    }

    if args.verbose && !sorted.is_empty() {
        println!("\n📋 详细失败日期:");
        for date in &sorted {
            let url = format!(
                "https://cn.govopendata.com/renminribao/{}/{}/{}/",
                &date[0..4],
                &date[5..7],
                &date[8..10]
            );
            println!("  {} -> {}", date, url);
        }
    }

    Ok(())
}

fn collect_log_files(dir: &Path) -> anyhow::Result<Vec<PathBuf>> {
    let mut files = Vec::new();
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let path = entry.path();
        if path.is_file() {
            if let Some(ext) = path.extension() {
                let ext_str = ext.to_string_lossy().to_lowercase();
                if ext_str == "txt" || ext_str == "log" {
                    files.push(path);
                }
            }
        }
    }
    if files.is_empty() {
        anyhow::bail!("未找到任何日志文件 (.txt 或 .log)");
    }
    Ok(files)
}

fn parse_log_file(file_path: &Path) -> anyhow::Result<(Vec<String>, PathBuf)> {
    let content = fs::read_to_string(file_path)?;
    let mut failed = HashSet::new();

    // 匹配 "失败 (尝试 3/3)" - 这是最终失败的标志
    let fail_re = Regex::new(
        r"请求\s+https://cn.govopendata.com/renminribao/(\d{4}/\d{2}/\d{2})/.*失败\s*\(尝试\s*3/3\)",
    )?;

    // 匹配 "获取日期页面失败" - 这也是最终失败的标志（重试3次后的最终错误消息）
    let fail_re2 = Regex::new(
        r"获取日期页面失败:\s*https://cn.govopendata.com/renminribao/(\d{4}/\d{2}/\d{2})/",
    )?;

    for line in content.lines() {
        // 匹配尝试3次都失败
        if let Some(caps) = fail_re.captures(line) {
            let date_str = caps[1].to_string().replace("/", "-");
            failed.insert(date_str);
        }
        // 匹配最终失败消息
        if let Some(caps) = fail_re2.captures(line) {
            let date_str = caps[1].to_string().replace("/", "-");
            failed.insert(date_str);
        }
    }

    Ok((failed.into_iter().collect(), file_path.to_path_buf()))
}

fn find_missing_intervals(dates: &[String]) -> Vec<(String, String, usize)> {
    if dates.is_empty() {
        return Vec::new();
    }

    let mut sorted: Vec<NaiveDate> = dates
        .iter()
        .filter_map(|d| NaiveDate::parse_from_str(d, "%Y-%m-%d").ok())
        .collect();
    sorted.sort();

    let mut intervals = Vec::new();
    let mut start = sorted[0];
    let mut end = sorted[0];
    let mut count = 1;

    for i in 1..sorted.len() {
        let prev = sorted[i - 1];
        let curr = sorted[i];
        let diff = curr.signed_duration_since(prev).num_days();

        if diff == 1 {
            end = curr;
            count += 1;
        } else {
            intervals.push((
                start.format("%Y-%m-%d").to_string(),
                end.format("%Y-%m-%d").to_string(),
                count,
            ));
            start = curr;
            end = curr;
            count = 1;
        }
    }

    intervals.push((
        start.format("%Y-%m-%d").to_string(),
        end.format("%Y-%m-%d").to_string(),
        count,
    ));

    intervals
}
