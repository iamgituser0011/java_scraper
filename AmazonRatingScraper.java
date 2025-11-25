import org.apache.commons.csv.CSVFormat;
import org.apache.commons.csv.CSVPrinter;
import org.openqa.selenium.*;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.io.*;
import java.util.*;

public class AmazonRatingScraper {

    public static void main(String[] args) {
        if (args.length < 2) {
            System.out.println("Usage: java AmazonRatingScraper <input_isbn_file.txt> <output_reviews.csv>");
            return;
        }

        String inputPath = args[0];
        String outputPath = args[1];

        try {
            scrape(inputPath, outputPath);
            System.out.println("✅ Scraping completed. Data saved to: " + outputPath);
        } catch (Exception e) {
            System.err.println("❌ Error during scraping: " + e.getMessage());
            e.printStackTrace();
        }
    }

    private static boolean isEnglish(String text) {
        return text.codePoints().allMatch(c -> c < 128);
    }

    private static void scrape(String inputTxt, String outputCsv) throws Exception {
        ChromeOptions options = new ChromeOptions();
        options.addArguments("--headless");
        options.addArguments("--no-sandbox");
        options.addArguments("--disable-dev-shm-usage");

        WebDriver driver = new ChromeDriver(options);
        WebDriverWait wait = new WebDriverWait(driver, 30);

        List<String> allIsbns = new ArrayList<>();
        try (BufferedReader reader = new BufferedReader(new FileReader(inputTxt))) {
            String line;
            while ((line = reader.readLine()) != null) {
                line = line.trim();
                if (!line.isEmpty() && !line.contains("E+")) {
                    allIsbns.add(line);
                }
            }
        }

        boolean fileExists = new File(outputCsv).exists();
        try (CSVPrinter printer = new CSVPrinter(new FileWriter(outputCsv, true),
                fileExists ? CSVFormat.DEFAULT : CSVFormat.DEFAULT.withHeader("ISBN", "user_names", "user_ratings", "title", "review_date", "Review"))) {

            for (int i = 0; i < allIsbns.size(); i++) {
                String isbn = allIsbns.get(i);
                String title = "Not Found";
                try {
                    driver.get("https://www.amazon.com/s?k=" + isbn);
                    wait.until(ExpectedConditions.presenceOfElementLocated(By.cssSelector("div.s-main-slot")));

                    try {
                        WebElement productLink = driver.findElement(By.cssSelector("span[data-component-type='s-product-image'] a"));
                        productLink.click();
                    } catch (Exception e) {
                        List<WebElement> allResults = driver.findElements(By.cssSelector("div[data-component-type='s-search-result']"));
                        if (!allResults.isEmpty()) {
                            allResults.get(0).findElement(By.cssSelector("h2 a")).click();
                        } else {
                            System.out.println("Skipped: ISBN not found -> " + isbn);
                            continue;
                        }
                    }

                    ArrayList<String> tabs = new ArrayList<>(driver.getWindowHandles());
                    driver.switchTo().window(tabs.get(tabs.size() - 1));
                    wait.until(ExpectedConditions.presenceOfElementLocated(By.id("productTitle")));

                    try {
                        title = driver.findElement(By.id("productTitle")).getText().trim();
                    } catch (Exception ignored) {}

                    List<WebElement> reviewLinks = driver.findElements(By.cssSelector("a[data-hook='see-all-reviews-link-foot'], a[href*='customerReviews']"));
                    if (!reviewLinks.isEmpty()) {
                        WebElement reviewLink = reviewLinks.get(0);
                        ((JavascriptExecutor) driver).executeScript("arguments[0].scrollIntoView(true);", reviewLink);
                        Thread.sleep(1000);
                        ((JavascriptExecutor) driver).executeScript("arguments[0].click();", reviewLink);
                        Thread.sleep(2000);
                        driver.switchTo().window(new ArrayList<>(driver.getWindowHandles()).get(driver.getWindowHandles().size() - 1));
                    } else {
                        System.out.println("No review link for: " + isbn);
                        continue;
                    }

                    int collected = 0;
                    while (collected < 15) {
                        Thread.sleep(2000);
                        List<WebElement> reviewBlocks = driver.findElements(By.xpath("//div[contains(@id,'customer_review')]"));
                        for (WebElement block : reviewBlocks) {
                            if (collected >= 15) break;
                            try {
                                String reviewer = block.findElement(By.cssSelector("span.a-profile-name")).getText().trim();
                                String reviewDate = block.findElement(By.cssSelector("span[data-hook='review-date']")).getText().trim();
                                String reviewText = block.findElement(By.cssSelector("span[data-hook='review-body'], div[data-hook='review-collapsed']")).getText().trim();
                                String rating = "N/A";
                                try {
                                    WebElement ratingIcon = block.findElement(By.cssSelector("i.a-icon-star"));
                                    String classAttr = ratingIcon.getAttribute("class");
                                    if (classAttr != null && classAttr.contains("a-star-")) {
                                        rating = classAttr.replaceAll(".*a-star-(\\d(?:-\\d)?).*", "$1").replace("-", ".");
                                    }
                                } catch (Exception e) {
                                    rating = "N/A";
                                }

                                if (!isEnglish(reviewer) || !isEnglish(reviewText)) continue;

                                printer.printRecord("=" + isbn, reviewer, rating, title, reviewDate, reviewText);
                                collected++;
                            } catch (Exception ignored) {}
                        }

                        try {
                            WebElement next = driver.findElement(By.cssSelector("li.a-last a"));
                            ((JavascriptExecutor) driver).executeScript("arguments[0].scrollIntoView(true);", next);
                            Thread.sleep(1000);
                            next.click();
                            Thread.sleep(2000);
                        } catch (Exception ex) {
                            break;
                        }
                    }
                } catch (Exception e) {
                    printer.printRecord("=" + isbn, "Error", "", "Error", "", "");
                }

                System.out.printf("Processed %d of %d%n", (i + 1), allIsbns.size());

                // 5–13 sec delay after each ISBN
                int delay = 5 + new Random().nextInt(9);
                Thread.sleep(delay * 1000L);

                // 3–4 min pause after every 50 ISBNs
                if ((i + 1) % 50 == 0 && i + 1 < allIsbns.size()) {
                    System.out.println("Cooling down after 50 ISBNs. Waiting 3–4 minutes...");
                    int pause = 180 + new Random().nextInt(61);
                    Thread.sleep(pause * 1000L);
                }

                while (driver.getWindowHandles().size() > 1) {
                    driver.close();
                    driver.switchTo().window(new ArrayList<>(driver.getWindowHandles()).get(0));
                }
            }
        }

        driver.quit();
    }
}
