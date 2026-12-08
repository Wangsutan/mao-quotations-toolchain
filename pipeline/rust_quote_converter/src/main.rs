mod converter;
mod models;

use std::env;
use std::path::Path;

fn main() {
    let args: Vec<String> = env::args().collect();

    // 默认路径（相对于项目根目录）
    let default_input = "../output/语录详细清单_合并后.csv".to_string();
    let default_output = "output/quotes_export.json".to_string();

    // 解析命令行参数
    let (input_path, output_path) = match args.len() {
        1 => {
            println!("📂 使用默认路径...");
            (default_input, default_output)
        }
        2 => {
            // 只指定了输入文件，输出文件自动生成
            let input = args[1].clone();
            let output = format!(
                "output/{}.json",
                Path::new(&input)
                    .file_stem()
                    .unwrap_or_default()
                    .to_string_lossy()
            );
            (input, output)
        }
        3 => {
            // 指定了输入和输出
            (args[1].clone(), args[2].clone())
        }
        _ => {
            eprintln!("用法:");
            eprintln!("  cargo run                              # 使用默认路径");
            eprintln!("  cargo run -- <输入文件>                # 指定输入文件");
            eprintln!("  cargo run -- <输入文件> <输出文件>     # 指定输入和输出");
            eprintln!("\n示例:");
            eprintln!("  cargo run -- ../output/多行语录_待审核.csv");
            eprintln!("  cargo run -- ../output/语录详细清单_合并后.csv ./output/result.json");
            return;
        }
    };

    // 确保输出目录存在
    if let Some(parent) = Path::new(&output_path).parent() {
        if !parent.exists() {
            std::fs::create_dir_all(parent).expect("无法创建输出目录");
        }
    }

    println!("📂 读取: {}", input_path);
    println!("📄 输出: {}", output_path);

    match converter::convert_csv_to_json(&input_path, &output_path) {
        Ok(stats) => {
            println!("✅ 转换完成！共处理 {} 条语录", stats);
        }
        Err(e) => eprintln!("❌ 转换失败: {}", e),
    }
}
