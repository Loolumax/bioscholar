"""
文献获取模块
支持从PDF文件、URL链接、在线网页获取文献
"""
import os
import re
import requests
import fitz  # PyMuPDF
from typing import Optional, Dict, Any
from pathlib import Path
from bs4 import BeautifulSoup
from dataclasses import dataclass
import logging
import xml.etree.ElementTree as ET

from ..utils.config import PAPERS_DIR, PARSER_CONFIG

logger = logging.getLogger("bioscholar")

@dataclass
class PaperContent:
    """文献内容"""
    source: str  # 来源（文件路径或URL）
    title: str
    authors: list
    abstract: str
    content: str  # 正文内容
    metadata: Dict[str, Any]
    source_type: str  # "pdf", "url", "html"


class LiteratureFetcher:
    """文献获取器"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0',
        })

    def fetch(self, source: str) -> PaperContent:
        """
        获取文献内容（自动识别来源类型）

        Args:
            source: 文献来源（文件路径、URL或标识符）

        Returns:
            PaperContent: 文献内容
        """
        # 判断来源类型
        if source.startswith("http://") or source.startswith("https://"):
            # URL来源
            if "arxiv.org" in source:
                return self._fetch_arxiv(source)
            elif "ncbi.nlm.nih.gov/pmc" in source:
                return self._fetch_pmc(source)
            elif "pubmed.ncbi.nlm.nih.gov" in source:
                # 提取 PubMed ID
                pmid_match = re.search(r'/(\d+)/?$', source)
                if pmid_match:
                    return self._fetch_pubmed_api(pmid_match.group(1))
                return self._fetch_webpage(source)
            else:
                return self._fetch_webpage(source)

        elif source.endswith(".pdf") or Path(source).is_file():
            # 本地文件
            return self._parse_pdf(source)
        
        elif source.isdigit():
            # 纯数字，可能是 PubMed ID
            return self._fetch_pubmed_api(source)

        else:
            # 可能是arXiv ID或其他标识符
            return self._fetch_by_identifier(source)

    def _fetch_pubmed_api(self, pmid: str) -> PaperContent:
        """使用 Entrez API 获取 PubMed 文献"""
        logger.info(f"通过 Entrez API 获取 PubMed: {pmid}")
        
        try:
            # 使用 E-utilities API 获取文献信息
            # API 是免费的，不需要 API key（但有限速）
            base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
            
            # 1. 获取文献摘要
            efetch_url = f"{base_url}/efetch.fcgi"
            params = {
                "db": "pubmed",
                "id": pmid,
                "rettype": "xml",
                "retmode": "xml"
            }
            
            response = requests.get(efetch_url, params=params, timeout=30)
            response.raise_for_status()
            
            # 解析 XML
            root = ET.fromstring(response.content)
            
            # 提取标题
            title_elem = root.find(".//ArticleTitle")
            title = title_elem.text if title_elem is not None else "Unknown Title"
            
            # 提取作者
            authors = []
            for author_elem in root.findall(".//Author"):
                lastname = author_elem.find("LastName")
                forename = author_elem.find("ForeName")
                if lastname is not None:
                    author_name = lastname.text
                    if forename is not None:
                        author_name = f"{author_name} {forename.text}"
                    authors.append(author_name)
            
            # 提取摘要
            abstract_parts = []
            for abstract_elem in root.findall(".//AbstractText"):
                text = "".join(abstract_elem.itertext())
                if text:
                    abstract_parts.append(text)
            abstract = " ".join(abstract_parts)
            
            # 提取关键词
            keywords = []
            for keyword_elem in root.findall(".//Keyword"):
                if keyword_elem.text:
                    keywords.append(keyword_elem.text)
            
            # 提取期刊信息
            journal_elem = root.find(".//Journal/Title")
            journal = journal_elem.text if journal_elem is not None else ""
            
            # 提取发表年份
            year_elem = root.find(".//PubDate/Year")
            year = year_elem.text if year_elem is not None else ""
            
            # 构建内容
            content = f"""Title: {title}

Authors: {', '.join(authors)}

Journal: {journal} ({year})

Abstract:
{abstract}

Keywords: {', '.join(keywords) if keywords else 'N/A'}
"""
            
            return PaperContent(
                source=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                title=title,
                authors=authors,
                abstract=abstract,
                content=content,
                metadata={
                    "pmid": pmid,
                    "journal": journal,
                    "year": year,
                    "keywords": keywords,
                },
                source_type="api"
            )
            
        except Exception as e:
            logger.error(f"Entrez API 获取失败: {e}")
            raise Exception(f"无法通过 API 获取 PubMed 文献 (PMID: {pmid}): {str(e)}")

    def _parse_pdf(self, file_path: str) -> PaperContent:
        """解析PDF文件"""
        logger.info(f"解析PDF文件: {file_path}")

        try:
            doc = fitz.open(file_path)

            # 提取文本
            full_text = ""
            for page in doc:
                full_text += page.get_text()

            # 提取元数据
            metadata = {
                "pages": len(doc),
                "file_size": os.path.getsize(file_path),
            }

            # 尝试从PDF元数据中获取标题
            if doc.metadata:
                metadata.update(doc.metadata)

            doc.close()

            # 简单分割标题、作者、摘要
            title = metadata.get("title", "Unknown Title")
            authors = []  # PDF元数据通常不包含作者，需要后续NLP提取
            abstract = self._extract_abstract_from_text(full_text)

            return PaperContent(
                source=file_path,
                title=title,
                authors=authors,
                abstract=abstract,
                content=full_text,
                metadata=metadata,
                source_type="pdf"
            )

        except Exception as e:
            logger.error(f"PDF解析失败: {e}")
            raise

    def _extract_abstract_from_text(self, text: str) -> str:
        """从文本中提取摘要"""
        # 简单的启发式规则：找到"Abstract"或"摘要"后的段落
        lines = text.split("\n")

        abstract_start = -1
        for i, line in enumerate(lines):
            line_lower = line.strip().lower()
            if line_lower in ["abstract", "摘要", "summary"]:
                abstract_start = i + 1
                break

        if abstract_start >= 0:
            # 收集摘要段落（直到遇到空行或下一个标题）
            abstract_lines = []
            for i in range(abstract_start, min(abstract_start + 20, len(lines))):
                line = lines[i].strip()
                if not line or line.isupper() or line.startswith("Introduction"):
                    break
                abstract_lines.append(line)

            return " ".join(abstract_lines)

        return ""

    def _fetch_arxiv(self, arxiv_url: str) -> PaperContent:
        """从arXiv获取论文"""
        logger.info(f"从arXiv获取: {arxiv_url}")

        try:
            # 提取arXiv ID
            import re
            arxiv_id_match = re.search(r'(\d{4}\.\d{4,5}|[a-z-]+/\d+)', arxiv_url)
            if not arxiv_id_match:
                raise ValueError(f"无法从URL中提取arXiv ID: {arxiv_url}")

            arxiv_id = arxiv_id_match.group(1)

            # 使用arXiv API获取元数据
            api_url = f"http://export.arxiv.org/api/query?id_list={arxiv_id}"
            response = self.session.get(api_url)
            response.raise_for_status()

            # 解析XML响应
            soup = BeautifulSoup(response.content, 'xml')

            # 提取元数据
            entry = soup.find('entry')
            title = entry.find('title').text.strip()
            authors = [author.find('name').text for author in entry.find_all('author')]
            abstract = entry.find('summary').text.strip()
            pdf_url = entry.find('link', {'type': 'application/pdf'})['href']

            # 下载PDF
            pdf_response = self.session.get(pdf_url)
            pdf_path = PAPERS_DIR / f"{arxiv_id.replace('/', '_')}.pdf"

            with open(pdf_path, 'wb') as f:
                f.write(pdf_response.content)

            # 解析PDF内容
            pdf_content = self._parse_pdf(str(pdf_path))

            # 更新元数据
            pdf_content.title = title
            pdf_content.authors = authors
            pdf_content.abstract = abstract
            pdf_content.metadata.update({
                "arxiv_id": arxiv_id,
                "arxiv_url": arxiv_url,
            })

            return pdf_content

        except Exception as e:
            logger.error(f"arXiv获取失败: {e}")
            raise

    def _fetch_pmc(self, pmc_url: str) -> PaperContent:
        """从PubMed Central获取论文"""
        logger.info(f"从PMC获取: {pmc_url}")

        try:
            # 获取页面
            response = self.session.get(pmc_url)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # 提取内容
            title = soup.find('h1', class_='content-title')
            title = title.text.strip() if title else "Unknown Title"

            abstract = soup.find('div', class_='abstract')
            abstract_text = abstract.get_text() if abstract else ""

            # 提取正文
            content_divs = soup.find_all('div', class_='tsec')
            full_text = "\n\n".join([div.get_text() for div in content_divs])

            # 提取作者
            authors = []
            author_div = soup.find('div', class_='authors')
            if author_div:
                for author in author_div.find_all('a', class_='author'):
                    authors.append(author.text.strip())

            return PaperContent(
                source=pmc_url,
                title=title,
                authors=authors,
                abstract=abstract_text,
                content=full_text,
                metadata={"pmc_url": pmc_url},
                source_type="html"
            )

        except Exception as e:
            logger.error(f"PMC获取失败: {e}")
            raise

    def _fetch_webpage(self, url: str) -> PaperContent:
        """从普通网页获取内容"""
        logger.info(f"从网页获取: {url}")

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # 移除脚本和样式
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()

            # 提取标题
            title = soup.find('title')
            title = title.text.strip() if title else "Unknown Title"
            
            # 尝试多种方式提取标题
            if title == "Unknown Title" or len(title) < 5:
                h1 = soup.find('h1')
                if h1:
                    title = h1.get_text().strip()

            # 提取摘要 - 尝试多种选择器
            abstract = ""
            abstract_selectors = [
                ('div', {'class': 'abstract'}),
                ('div', {'class': 'Abstract'}),
                ('section', {'class': 'abstract'}),
                ('p', {'class': 'abstract'}),
                ('div', {'id': 'abstract'}),
                ('meta', {'name': 'description'}),
            ]
            for tag, attrs in abstract_selectors:
                elem = soup.find(tag, attrs) if attrs else soup.find(tag)
                if elem:
                    if tag == 'meta':
                        abstract = elem.get('content', '')
                    else:
                        abstract = elem.get_text().strip()
                    if abstract:
                        break

            # 提取正文
            content_parts = []
            
            # 尝试找到主要内容区域
            main_selectors = [
                {'class': 'article-content'},
                {'class': 'article-body'},
                {'class': 'main-content'},
                {'class': 'content'},
                {'id': 'content'},
                {'role': 'main'},
            ]
            
            main_content = None
            for selector in main_selectors:
                main_content = soup.find('div', selector) or soup.find('article', selector)
                if main_content:
                    break
            
            content_area = main_content if main_content else soup
            
            for tag in content_area.find_all(['p', 'h1', 'h2', 'h3', 'h4']):
                text = tag.get_text().strip()
                if text and len(text) > 20:
                    content_parts.append(text)

            full_text = "\n\n".join(content_parts)

            if not abstract and full_text:
                abstract = full_text.split("\n\n")[0][:500]

            return PaperContent(
                source=url,
                title=title,
                authors=[],
                abstract=abstract,
                content=full_text,
                metadata={"url": url},
                source_type="html"
            )

        except Exception as e:
            logger.error(f"网页获取失败: {e}")
            # 尝试使用 Sci-Hub 或其他镜像
            return self._fetch_via_alternative(url, str(e))

    def _fetch_via_alternative(self, url: str, original_error: str) -> PaperContent:
        """通过备选方式获取内容"""
        import time
        
        # 尝试添加延迟后重试
        time.sleep(2)
        
        try:
            # 尝试使用不同的 headers
            alt_headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Referer': 'https://www.google.com/',
            }
            
            response = self.session.get(url, headers=alt_headers, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            title = soup.find('title')
            title = title.text.strip() if title else "Unknown Title"
            
            content_parts = []
            for tag in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4']):
                text = tag.get_text().strip()
                if text and len(text) > 20:
                    content_parts.append(text)
            
            full_text = "\n\n".join(content_parts)
            abstract = full_text.split("\n\n")[0][:500] if full_text else ""
            
            return PaperContent(
                source=url,
                title=title,
                authors=[],
                abstract=abstract,
                content=full_text,
                metadata={"url": url, "method": "alternative"},
                source_type="html"
            )
            
        except Exception as e:
            logger.error(f"备选获取也失败: {e}")
            raise Exception(f"无法获取网页内容。原始错误: {original_error}。请尝试:\n1. 手动下载PDF文件\n2. 使用PubMed/arXiv链接\n3. 检查网址是否正确")

    def _fetch_by_identifier(self, identifier: str) -> PaperContent:
        """通过标识符获取论文"""
        # 尝试作为arXiv ID
        if identifier.count('.') == 1 or '/' in identifier:
            return self._fetch_arxiv(f"https://arxiv.org/abs/{identifier}")

        # 尝试作为DOI
        if identifier.startswith('10.'):
            return self._fetch_by_doi(identifier)

        raise ValueError(f"无法识别的标识符: {identifier}")

    def _fetch_by_doi(self, doi: str) -> PaperContent:
        """通过DOI获取论文"""
        logger.info(f"通过DOI获取: {doi}")

        try:
            # 使用DOI解析服务
            url = f"https://doi.org/{doi}"
            response = self.session.get(url, allow_redirects=True)
            final_url = response.url

            # 根据最终URL类型处理
            if "arxiv.org" in final_url:
                return self._fetch_arxiv(final_url)
            elif "ncbi.nlm.nih.gov/pmc" in final_url:
                return self._fetch_pmc(final_url)
            else:
                return self._fetch_webpage(final_url)

        except Exception as e:
            logger.error(f"DOI解析失败: {e}")
            raise
