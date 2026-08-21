import requests
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
import yfinance as yf
from exa_py import Exa
from edgar import Company, set_identity
from apify_client import ApifyClient
from app.config import config

def _crust_get(endpoint: str, params: dict) -> dict:
    """Helper to call CrustAPI."""
    headers = {"x-api-key": config.CRUSTAPI_KEY}
    try:
        response = requests.get(
            f"https://crustapi.com/v1/{endpoint}",
            params=params,
            headers=headers,
            timeout=20
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}

@tool
def web_search(query: str, max_results: int = 5) -> str:
    """
    Search the web for recent articles, news, and blog posts.
    Useful for general market trends, competitor mentions, and industry news.
    """
    try:
        search = TavilySearch(max_results=max_results)
        response = search.invoke(query)

        if not response:
            return "No results found."

        if isinstance(response, dict):
            results = response.get("results", [])
        else:
            results = response

        if not results:
            return "No results found."

        formatted = []

        for r in results[:max_results]:
            if isinstance(r, dict):
                title = r.get("title", "No title")
                url = r.get("url", "")
                content = r.get("content", "")

                formatted.append(
                    f"Title: {title}\n"
                    f"URL: {url}\n"
                    f"Content: {content[:500]}..."
                )
            else:
                formatted.append(str(r)[:600])

        return "\n\n".join(formatted)

    except Exception as e:
        return f"Web search error: {str(e)}"


@tool
def company_profile_search(company_name: str) -> str:
    """
    Get company profile information including:
    - Google Maps location / business details
    - Up to 2 Google Images
    - LinkedIn Company page data
    
    Args:
        company_name: Name of the company (e.g. "OpenAI", "Stripe", "HubSpot")
    """
    results = {
        "company": company_name,
        "maps": None,
        "images": [],
        "linkedin": None,
    }

    maps_data = _crust_get("search", {
        "type": "maps",
        "q": company_name,
        "limit": 3
    })
    
    if "error" not in maps_data:
        places = maps_data.get("results") or maps_data.get("maps") or []
        if places:
            top = places[0]
            results["maps"] = {
                "name": top.get("title") or top.get("name"),
                "address": top.get("address"),
                "phone": top.get("phone"),
                "website": top.get("website"),
                "rating": top.get("rating"),
                "reviews_count": top.get("reviews") or top.get("reviewCount"),
                "maps_url": top.get("link") or top.get("url"),
                "latitude": top.get("latitude") or top.get("lat"),
                "longitude": top.get("longitude") or top.get("lng"),
            }

    images_data = _crust_get("search", {
        "type": "images",
        "q": f"{company_name} logo OR office OR headquarters",
        "limit": 2
    })
    
    if "error" not in images_data:
        imgs = images_data.get("results") or images_data.get("images") or []
        for img in imgs[:2]:
            results["images"].append({
                "title": img.get("title"),
                "image_url": img.get("imageUrl") or img.get("url") or img.get("link"),
                "source": img.get("source") or img.get("sourceUrl"),
            })

    linkedin_data = _crust_get("linkedin", {
        "type": "company",
        "q": company_name,          
    })
    
    if "error" not in linkedin_data:
        company = linkedin_data.get("company") or linkedin_data.get("profile") or linkedin_data
        if company:
            results["linkedin"] = {
                "name": company.get("name"),
                "universal_name": company.get("universalName") or company.get("publicIdentifier"),
                "tagline": company.get("tagline") or company.get("headline"),
                "description": (company.get("description") or company.get("about") or "")[:600],
                "website": company.get("website"),
                "industry": company.get("industry"),
                "company_size": company.get("companySize") or company.get("staffCount"),
                "followers": company.get("followerCount") or company.get("followers"),
                "headquarters": company.get("headquarters") or company.get("location"),
                "linkedin_url": company.get("linkedinUrl") or company.get("url"),
                "logo": company.get("logo") or company.get("logoUrl"),
            }

    output = [f"### Company Profile: {company_name}\n"]

    if results["maps"]:
        m = results["maps"]
        output.append("**Google Maps / Location**")
        output.append(f"- Name: {m.get('name')}")
        output.append(f"- Address: {m.get('address')}")
        output.append(f"- Phone: {m.get('phone')}")
        output.append(f"- Website: {m.get('website')}")
        output.append(f"- Rating: {m.get('rating')} ({m.get('reviews_count')} reviews)")
        output.append(f"- Maps URL: {m.get('maps_url')}")
        if m.get("latitude") and m.get("longitude"):
            output.append(f"- Coordinates: {m['latitude']}, {m['longitude']}")
        output.append("")

    if results["images"]:
        output.append("**Google Images (max 2)**")
        for i, img in enumerate(results["images"], 1):
            output.append(f"{i}. {img.get('title')}")
            output.append(f"   URL: {img.get('image_url')}")
        output.append("")

    if results["linkedin"]:
        li = results["linkedin"]
        output.append("**LinkedIn Company**")
        output.append(f"- Name: {li.get('name')}")
        output.append(f"- Tagline: {li.get('tagline')}")
        output.append(f"- Industry: {li.get('industry')}")
        output.append(f"- Company Size: {li.get('company_size')}")
        output.append(f"- Followers: {li.get('followers')}")
        output.append(f"- Headquarters: {li.get('headquarters')}")
        output.append(f"- Website: {li.get('website')}")
        output.append(f"- LinkedIn URL: {li.get('linkedin_url')}")
        if li.get("description"):
            output.append(f"- About: {li['description']}")
        output.append("")

    if not any([results["maps"], results["images"], results["linkedin"]]):
        return f"No profile data found for '{company_name}'."

    return "\n".join(output)


@tool
def professional_profile_search(
    person_name: str,
    linkedin_url: str = None
) -> str:
    """
    Get detailed LinkedIn professional profile information for a person.
    """

    try:
        if linkedin_url:
            params = {
                "type": "profile",
                "url": linkedin_url
            }
        else:
            params = {
                "type": "search",
                "q": person_name,
                "limit": 1
            }

        data = _crust_get("linkedin", params)

        if "error" in data:
            return (
                f"Error fetching profile for "
                f"'{person_name}': {data['error']}"
            )

        profile = data.get("profile")

        if not profile:
            candidates = data.get("results") or []

            if candidates and isinstance(candidates[0], dict):
                profile = candidates[0]

        if not profile or not isinstance(profile, dict):
            return f"No LinkedIn profile found for '{person_name}'."

        name = (
            profile.get("name")
            or f"{profile.get('firstName', '')} "
               f"{profile.get('lastName', '')}".strip()
        )

        headline = (
            profile.get("headline")
            or profile.get("currentTitle")
        )

        location = profile.get("location", {})

        if isinstance(location, dict):
            location_text = (
                location.get("linkedinText")
                or location.get("parsed", {}).get("text")
            )
        else:
            location_text = str(location)

        about = (
            profile.get("about")
            or profile.get("summary")
            or ""
        )

        followers = (
            profile.get("followerCount")
            or profile.get("followers")
        )

        connections = (
            profile.get("connectionsCount")
            or profile.get("connections")
        )

        experience = (
            profile.get("experience")
            or profile.get("positions")
            or []
        )

        education = profile.get("education") or []

        skills = profile.get("skills") or []

        if skills and isinstance(skills[0], dict):
            skills = [
                s.get("name")
                for s in skills
                if s.get("name")
            ]

        certifications = profile.get("certifications") or []

        output = [
            f"### Professional Profile: {name}\n"
        ]

        output.append(
            f"**Headline:** {headline or 'N/A'}"
        )

        output.append(
            f"**Location:** {location_text or 'N/A'}"
        )

        if followers:
            output.append(f"**Followers:** {followers}")

        if connections:
            output.append(f"**Connections:** {connections}")

        output.append(
            f"**LinkedIn URL:** "
            f"{profile.get('linkedinUrl') or profile.get('url') or 'N/A'}"
        )

        output.append("")

        if about:
            output.append("**About**")
            output.append(
                about[:700] +
                ("..." if len(about) > 700 else "")
            )
            output.append("")

        if experience:
            output.append("**Experience**")

            for exp in experience[:6]:
                title = (
                    exp.get("position")
                    or exp.get("title")
                    or "N/A"
                )

                company = (
                    exp.get("companyName")
                    or exp.get("company")
                    or "N/A"
                )

                duration = (
                    exp.get("duration")
                    or exp.get("period")
                    or ""
                )

                location_exp = exp.get("location") or ""

                description = exp.get("description") or ""

                output.append(
                    f"- **{title}** at {company}"
                )

                if duration:
                    output.append(
                        f"  Duration: {duration}"
                    )

                if location_exp:
                    output.append(
                        f"  Location: {location_exp}"
                    )

                if description:
                    output.append(
                        f"  {description[:250]}..."
                    )

            output.append("")

        if education:
            output.append("**Education**")

            for edu in education[:4]:
                school = (
                    edu.get("schoolName")
                    or edu.get("school")
                    or "N/A"
                )

                degree = edu.get("degree") or ""
                field = edu.get("fieldOfStudy") or edu.get("field") or ""

                period = edu.get("period") or ""

                line = f"- {school}"

                if degree or field:
                    line += f" | {degree} {field}".strip()

                if period:
                    line += f" ({period})"

                output.append(line)

            output.append("")

        if skills:
            output.append("**Skills**")
            output.append(", ".join(skills[:15]))
            output.append("")

        if certifications:
            output.append("**Certifications**")

            for cert in certifications[:5]:
                title = (
                    cert.get("title")
                    or cert.get("name")
                    or "N/A"
                )

                issuer = (
                    cert.get("issuedBy")
                    or cert.get("authority")
                    or ""
                )

                date = (
                    cert.get("issuedOn")
                    or cert.get("issuedAt")
                    or ""
                )

                line = f"- {title}"

                if issuer:
                    line += f" | {issuer}"

                if date:
                    line += f" ({date})"

                output.append(line)

            output.append("")

        return "\n".join(output)

    except Exception as e:
        return (
            f"Error searching professional profile "
            f"for '{person_name}': {str(e)}"
        )

@tool
def research_papers_search(query: str, num_results: int = 5) -> str:
    """
    Search for academic research papers and scientific publications related to the query.
    Useful for deep market analysis, technology trends, and academic insights.
    
    Args:
        query: The research topic or question (e.g. "transformer alternatives for long context")
        num_results: Number of papers to return (default 5, max recommended 10)
    """
    try:
        exa = Exa(api_key=config.EXA_API_KEY)

        results = exa.search(
            query,
            num_results=min(num_results, 10),
            category="publication",          
            type="auto",
            contents={
                "text": True,                
                "highlights": True           
            }
        )

        if not results.results:
            return f"No research papers found for: '{query}'"

        output = [f"### Research Papers for: \"{query}\"\n"]

        for i, paper in enumerate(results.results, 1):
            title = paper.title or "Untitled"
            url = paper.url or ""
            published = getattr(paper, "published_date", None) or getattr(paper, "publishedDate", None)
            author = getattr(paper, "author", None)

            snippet = ""
            if hasattr(paper, "highlights") and paper.highlights:
                snippet = " ".join(paper.highlights)[:400]
            elif hasattr(paper, "text") and paper.text:
                snippet = paper.text[:400]

            output.append(f"**{i}. {title}**")
            if author:
                output.append(f"   Authors: {author}")
            if published:
                output.append(f"   Published: {published[:10]}")
            output.append(f"   URL: {url}")
            if snippet:
                output.append(f"   Summary: {snippet}...")
            output.append("")

        return "\n".join(output)

    except Exception as e:
        return f"Error while searching research papers: {str(e)}"


@tool
def get_financial_data(ticker: str) -> str:
    """
    Get financial data and stock price information for a public company using its ticker symbol.
    Returns key metrics like market cap, PE ratio, revenue, etc.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        
        data = {
            "Company": info.get("longName"),
            "Sector": info.get("sector"),
            "Industry": info.get("industry"),
            "Market Cap": info.get("marketCap"),
            "Current Price": info.get("currentPrice"),
            "PE Ratio": info.get("trailingPE"),
            "Forward PE": info.get("forwardPE"),
            "Revenue": info.get("totalRevenue"),
            "Profit Margins": info.get("profitMargins"),
            "52 Week High": info.get("fiftyTwoWeekHigh"),
            "52 Week Low": info.get("fiftyTwoWeekLow"),
        }
        
        return "\n".join(f"{k}: {v}" for k, v in data.items() if v is not None)
    
    except Exception as e:
        return f"Error fetching financial data for {ticker}: {str(e)}"


@tool
def get_sec_filings(ticker: str, filing_type: str = "10-K") -> str:
    """
    Retrieve official SEC filings (10-K, 10-Q, 8-K, etc.) for a public company.
    Useful for financial statements, risk factors, and business descriptions.
    
    Args:
        ticker: Stock ticker symbol (e.g. "AAPL", "MSFT", "NVDA")
        filing_type: Type of filing - "10-K", "10-Q", "8-K", etc. (default: "10-K")
    """
    try:
        set_identity(config.SEC_IDENTITY)

        company = Company(ticker.upper())
        filings = company.get_filings(form=filing_type)

        if not filings:
            return f"No {filing_type} filings found for {ticker.upper()}."

        latest = filings.latest()
        filing_date = getattr(latest, "filing_date", "Unknown")
        
        try:
            obj = latest.obj()
            
            output = [
                f"### Latest {filing_type} for {ticker.upper()}",
                f"**Filing Date:** {filing_date}",
                f"**Company:** {company.name if hasattr(company, 'name') else ticker.upper()}",
                ""
            ]

            if hasattr(obj, "business") and obj.business:
                output.append("**Item 1 – Business Description**")
                output.append(str(obj.business)[:1800] + "...\n")

            if hasattr(obj, "risk_factors") and obj.risk_factors:
                output.append("**Item 1A – Risk Factors**")
                output.append(str(obj.risk_factors)[:1500] + "...\n")

            if hasattr(obj, "management_discussion") and obj.management_discussion:
                output.append("**Item 7 – Management Discussion (MD&A)**")
                output.append(str(obj.management_discussion)[:1500] + "...\n")

            return "\n".join(output)

        except Exception:
            text = latest.text()
            return (
                f"### Latest {filing_type} for {ticker.upper()}\n"
                f"**Filing Date:** {filing_date}\n\n"
                f"{text[:3500]}..."
            )

    except Exception as e:
        return f"Error retrieving {filing_type} for {ticker}: {str(e)}"


@tool
def social_media_search(query: str, platform: str = "instagram", max_results: int = 8) -> str:
    """
    Search social media platforms (Instagram, TikTok, Twitter/X, etc.) for mentions,
    sentiment, and trends related to a brand, product, or topic.
    
    Args:
        query: Brand, product, hashtag or topic (e.g. "Nike", "OpenAI", "#AIagents")
        platform: One of "instagram", "tiktok", "twitter" (default: "instagram")
        max_results: Maximum number of posts to return (default 8)
    """
    client = ApifyClient(config.APIFY_API_TOKEN)
    platform = platform.lower().strip()

    try:
        if platform == "instagram":
            run_input = {
                "search": query,
                "searchType": "hashtag",
                "resultsLimit": max_results,
            }
            actor_id = "apify/instagram-hashtag-scraper"

        elif platform == "tiktok":
            run_input = {
                "hashtags": [query.replace("#", "")],
                "resultsPerPage": max_results,
            }
            actor_id = "clockworks/tiktok-scraper"

        elif platform in ("twitter", "x"):
            run_input = {
                "searchTerms": [query],
                "maxTweets": max_results,
            }
            actor_id = "apidojo/tweet-scraper"

        else:
            return f"Unsupported platform: {platform}. Use 'instagram', 'tiktok', or 'twitter'."

        run = client.actor(actor_id).call(run_input=run_input)

        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        if not items:
            return f"No results found for '{query}' on {platform}."

        output = [f"### Social Media Results – {platform.title()} | Query: \"{query}\"\n"]

        for i, item in enumerate(items[:max_results], 1):
            text = (
                item.get("caption")
                or item.get("text")
                or item.get("fullText")
                or item.get("description")
                or ""
            )
            author = (
                item.get("ownerUsername")
                or item.get("authorMeta", {}).get("name")
                or item.get("user", {}).get("name")
                or item.get("username")
                or "Unknown"
            )
            likes = (
                item.get("likesCount")
                or item.get("diggCount")
                or item.get("likeCount")
                or item.get("likes")
                or 0
            )
            url = (
                item.get("url")
                or item.get("webVideoUrl")
                or item.get("tweetUrl")
                or ""
            )

            output.append(f"**{i}. @{author}**")
            output.append(f"   Likes: {likes}")
            if url:
                output.append(f"   URL: {url}")
            if text:
                output.append(f"   Content: {text[:280]}{'...' if len(text) > 280 else ''}")
            output.append("")

        return "\n".join(output)

    except Exception as e:
        return f"Error while searching {platform}: {str(e)}"


tools = [
    web_search,
    company_profile_search,
    professional_profile_search,
    research_papers_search,
    get_financial_data,
    get_sec_filings,
    social_media_search,
]