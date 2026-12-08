use crate::models::{CsvQuote, Quote, QuoteExport};
use chrono::Utc;
use csv::ReaderBuilder;
use std::error::Error;
use std::fs::File;
use std::io::Write;
use std::path::Path;

pub fn convert_csv_to_json(input_path: &str, output_path: &str) -> Result<usize, Box<dyn Error>> {
    // 检查输入文件是否存在
    if !Path::new(input_path).exists() {
        return Err(format!("输入文件不存在: {}", input_path).into());
    }

    // 读取 CSV
    let file = File::open(input_path)?;
    let mut reader = ReaderBuilder::new()
        .has_headers(true)
        .flexible(true)
        .from_reader(file);

    let mut quotes = Vec::new();

    for result in reader.deserialize() {
        let record: CsvQuote = result?;
        let date = format_date(&record.date);
        let quote = Quote::new(record.content, date);
        quotes.push(quote);
    }

    // 构建输出
    let export = QuoteExport {
        version: "1.3.0".to_string(),
        exported_at: Utc::now().to_rfc3339(),
        quotes,
    };

    let total = export.quotes.len();

    // 写入 JSON
    let output_json = serde_json::to_string_pretty(&export)?;
    let mut out_file = File::create(output_path)?;
    out_file.write_all(output_json.as_bytes())?;

    Ok(total)
}

fn format_date(date_str: &str) -> String {
    // 输入: YYYY-MM-DD
    // 输出: YYYY-MM-DDTHH:MM:SS.000
    format!("{}T00:00:00.000", date_str)
}
