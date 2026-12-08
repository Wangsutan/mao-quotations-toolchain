use serde::{Deserialize, Serialize};
use uuid::Uuid;

/// 从 CSV 读取的原始语录记录
#[derive(Debug, Deserialize)]
pub struct CsvQuote {
    pub content: String,
    pub date: String,
    pub title: String,
    pub url: String,
}

/// 输出 JSON 格式（完全匹配参考格式）
#[derive(Debug, Serialize)]
pub struct QuoteExport {
    pub version: String,
    #[serde(rename = "exportedAt")]
    pub exported_at: String,
    pub quotes: Vec<Quote>,
}

/// 单条语录（完全匹配参考格式）
#[derive(Debug, Serialize)]
pub struct Quote {
    pub id: String,
    pub text: String,
    pub source: String,
    #[serde(rename = "createdAt")]
    pub created_at: String,
    pub tags: Vec<String>,
    pub language: String,
    #[serde(rename = "isStarred")]
    pub is_starred: bool,
    pub authors: Vec<String>,
    pub collections: Vec<String>,
    pub categories: Vec<String>,
}

impl Quote {
    pub fn new(text: String, date: String) -> Self {
        Self {
            id: Uuid::new_v4().to_string(),
            text,
            source: "人民日报".to_string(),
            created_at: date,
            tags: vec![],
            language: "zh".to_string(),
            is_starred: false,
            authors: vec!["毛泽东".to_string()],
            collections: vec!["人民日报刊载的《毛主席语录》".to_string()],
            categories: vec![],
        }
    }
}
