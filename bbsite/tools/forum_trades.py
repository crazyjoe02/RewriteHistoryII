"""Trades read from the WIS forum trade threads (raw_trades/forum_trade_threads.txt), 1923-1971.

Each entry: (season, team A, what A sends, team B, what B sends).
Teams are written by nickname as of that season ("Reds", "Robins", "Senators", "Colt .45s" ...).
Anything that starts with "the " or "$" is a pick/cash/note, everything else is a player.
Writes data/<season>/pick_trades.json (the write-ups) and data/<season>/trades.csv (player moves).
Only confirmed trades are listed; offers and cancelled deals are left out.
"""
import csv, json, os, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
sys.path.insert(0, HERE)
from parse_standings import eras_for  # noqa: E402

ORD = {1: "1st", 2: "2nd", 3: "3rd"}


def P(team, rnd, year, extra=""):
    o = ORD.get(rnd, f"{rnd}th")
    return f"the {team} {o} Round Pick in {year}{extra}"


T = [
 # ---- 1923 ----
 (1923, "Athletics", [P("Athletics", 2, 1923)], "Reds", [P("Reds", 2, 1924)]),
 (1923, "Giants", [P("Giants", 1, 1925), P("Giants", 4, 1925)], "Tigers", [P("Tigers", 1, 1924), P("Tigers", 1, 1925)]),
 # ---- 1924 ----
 (1924, "Pirates", [P("Pirates", 1, 1925)], "Yankees", [P("Yankees", 1, 1924)]),
 (1924, "Red Sox", ["the Red Sox 2nd Round Pick in 1924 (2.01)"], "Reds", ["Socks Seibold", P("Reds", 1, 1926)]),
 (1924, "Pirates", ["Casey Stengel"], "Braves", [P("Braves", 3, 1924)]),
 (1924, "Red Sox", [P("Cardinals", 2, 1924)], "Pirates", [P("Pirates", 2, 1925), "the Pirates 3rd Round Pick in 1925"]),
 (1924, "Indians", ["the Indians 2nd Round Pick in 1924 (2.07)"], "Reds", [P("Reds", 2, 1925)]),
 (1924, "Phillies", [P("Phillies", 1, 1925)], "Red Sox", ["Joe Judge", P("Red Sox", 2, 1925)]),
 # ---- 1925 ----
 (1925, "Athletics", ["Ty Cobb", P("Athletics", 1, 1925), P("Athletics", 1, 1926)], "Cardinals", [P("Cardinals", 1, 1925)]),
 (1925, "Tigers", ["the White Sox 1st Round Pick in 1925 (1.04)"], "Yankees", [P("Yankees", 1, 1926)]),
 (1925, "Cardinals", ["the Athletics 1st Round Pick in 1925 (1.11)"], "Tigers", [P("Tigers", 2, 1927)]),
 # ---- 1926 ----
 (1926, "Phillies", [P("Phillies", 1, 1926), P("Phillies", 4, 1926)], "Pirates", [P("Pirates", 1, 1927), P("Pirates", 2, 1926)]),
 (1926, "Reds", ["Hughie Critz", "Ray Kolp", P("Reds", 2, 1926)], "Braves", ["Rogers Hornsby"]),
 (1926, "Tigers", ["Wally Pipp", P("Tigers", 1, 1927), P("Tigers", 2, 1926)], "Braves", ["the Reds 2nd Round Pick in 1926"]),
 (1926, "Cardinals", ["the Athletics 1st Round Pick in 1926 (1.03)"], "Yankees", ["Curt Walker", "Ownie Carroll"]),
 # ---- 1927 ----
 (1927, "Phillies", ["Jimmie Wilson", "Urban Shocker", P("Pirates", 1, 1927), P("Phillies", 1, 1927), P("Phillies", 1, 1929)],
        "Yankees", ["Elam Vangilder", "the Yankees 1st Round Pick in 1927 (1.01)"]),
 (1927, "Tigers", ["Bucky Harris"], "Yankees", [P("Yankees", 3, 1927)]),
 (1927, "Red Sox", ["Marty McManus", P("Red Sox", 2, 1927)], "Yankees", [P("Yankees", 2, 1927)]),
 (1927, "Reds", ["Milt Gaston", P("Reds", 1, 1928)], "Athletics", ["Woody English"]),
 (1927, "Cardinals", [P("Cardinals", 4, 1928)], "Yankees", ["Fred Frankhouse"]),
 # ---- 1928 ----
 (1928, "Phillies", ["Hal Head"], "Yankees", [P("Yankees", 3, 1928)]),
 (1928, "Tigers", ["Harry Heilmann", "Waite Hoyt"], "Athletics", [P("Athletics", 1, 1929), P("Athletics", 2, 1929)]),
 # ---- 1929 ----
 (1929, "Yankees", ["the Yankees 1st Round Pick in 1929 (1.03)"], "Pirates", ["Glenn Wright", "the Pirates 1st Round Pick in 1929 (1.09)"]),
 # ---- 1930 ----
 (1930, "Pirates", [P("Pirates", 1, 1930), P("Pirates", 1, 1931)], "White Sox", [P("White Sox", 1, 1930)]),
 (1930, "Cardinals", ["Tommy Thevenow", "the Cardinals 1st Round Pick in 1930 (1.01)"], "Phillies", ["Hack Wilson", P("Phillies", 1, 1931)]),
 (1930, "Cardinals", ["Hack Wilson"], "Yankees", [P("Yankees", 1, 1931)]),
 (1930, "Robins", ["Gus Mancuso"], "Tigers", ["Johnny Heving", P("Tigers", 1, 1931)]),
 # ---- 1931 ----
 (1931, "Athletics", [P("Athletics", 1, 1931)], "Cardinals", ["Leo Durocher", P("Cardinals", 1, 1933)]),
 (1931, "Cardinals", ["the Cardinals 1st Round Pick in 1931 (1.03)"], "Reds", ["the Reds 1st Round Pick in 1931 (1.06)", P("Reds", 3, 1932)]),
 (1931, "Athletics", [P("Athletics", 2, 1931)], "Reds", [P("Reds", 2, 1932)]),
 (1931, "Phillies", ["Ray Hayworth", P("Phillies", 1, 1932)], "Cardinals", []),
 (1931, "White Sox", [P("White Sox", 2, 1932)], "Braves", ["Tony Cuccinello"]),
 # ---- 1932 ----
 (1932, "Dodgers", [P("Dodgers", 1, 1933)], "Tigers", [P("Tigers", 1, 1932)]),
 # ---- 1933 ----
 (1933, "Pirates", [P("Pirates", 2, 1933), P("Pirates", 3, 1934)], "Dodgers", ["Sam Leslie"]),
 (1933, "Indians", [P("Indians", 1, 1933)], "Tigers", ["Babe Herman", P("Tigers", 2, 1934)]),
 (1933, "Tigers", ["Dick Bartell", P("Tigers", 1, 1934), P("Tigers", 1, 1935)], "Reds", [P("Reds", 1, 1933)]),
 (1933, "Red Sox", ["Danny Macfayden", "Rube Walberg", P("Red Sox", 1, 1933)], "White Sox", ["the White Sox 1st Round Pick in 1933 (1.01)"]),
 (1933, "Yankees", ["the Yankees 1st Round Pick in 1933 (1.06)"], "Phillies", ["Bill Walker", "the Phillies 1st Round Pick in 1933 (1.08)", P("Phillies", 1, 1935)]),
 (1933, "Pirates", ["Joe Cronin"], "Indians", ["Odell Hale", "John Stone", P("Indians", 2, 1934)]),
 (1933, "Indians", ["Willie Kamm", "Clint Brown"], "Phillies", [P("Phillies", 2, 1934), P("Phillies", 4, 1934)]),
 # ---- 1934 ----
 (1934, "Reds", [P("Tigers", 1, 1934), P("Reds", 4, 1934)], "Dodgers", ["Freddie Fitzsimmons", P("Dodgers", 2, 1934)]),
 (1934, "Senators", ["the Senators 2nd Round Picks in 1934 (own and the Cardinals')"], "Cardinals", [P("Cardinals", 1, 1934)]),
 (1934, "Senators", [P("Senators", 1, 1935)], "Red Sox", [P("Red Sox", 1, 1934)]),
 (1934, "Phillies", [P("Phillies", 4, 1935)], "Indians", [P("Indians", 4, 1934)]),
 # ---- 1935 ----
 (1935, "Reds", ["Johnny Moore", P("Tigers", 1, 1935)], "White Sox", [P("White Sox", 1, 1935)]),
 (1935, "Phillies", [P("Phillies", 2, 1936)], "Cardinals", ["Paul Dean"]),
 (1935, "Phillies", [P("Phillies", 2, 1937)], "White Sox", ["Oral Hildebrand"]),
 (1935, "Phillies", [P("Phillies", 1, 1936), "the draft rights to Claude Passeau", P("Phillies", 3, 1937)], "Pirates", ["Cy Blanton", "Odell Hale"]),
 # ---- 1936 ----
 (1936, "Reds", ["Lou Gehrig"], "Yankees", [P("Reds", 1, 1937)]),
 (1936, "Yankees", ["Billy Werber", P("Reds", 2, 1937), P("Phillies", 2, 1937)], "White Sox", ["the White Sox pick on the clock in the 1936 Draft"]),
 (1936, "Dodgers", [P("Dodgers", 1, 1936), P("Dodgers", 3, 1937)], "Senators", ["Mule Haas", P("Senators", 2, 1936), P("Senators", 1, 1937)]),
 (1936, "Dodgers", ["Lew Riggs", P("Senators", 2, 1936)], "Pirates", [P("Pirates", 2, 1936)]),
 (1936, "Pirates", ["the Pirates 5th Round Pick in 1936 (5.01)"], "Dodgers", ["Mule Haas"]),
 (1936, "Tigers", [P("Tigers", 3, 1938)], "Indians", ["Johnny Broaca"]),
 # ---- 1937 ----
 (1937, "Yankees", [P("Yankees", 2, 1938), "the draft rights to Joe Gordon"], "Indians", [P("Indians", 2, 1937)]),
 (1937, "Indians", [P("Indians", 3, 1937), P("Tigers", 3, 1938)], "Tigers", [P("Tigers", 3, 1937), P("Tigers", 2, 1938)]),
 (1937, "Tigers", [P("Tigers", 1, 1938)], "Cardinals", [P("Cardinals", 1, 1937)]),
 (1937, "Phillies", [P("Phillies", 1, 1938)], "Dodgers", ["the Dodgers 1st Round Pick in 1937 (1.05)"]),
 (1937, "White Sox", ["the Phillies 2nd Round Pick in 1937 (2.04)"], "Reds", ["Rollie Hemsley", P("Reds", 2, 1939)]),
 (1937, "Reds", [P("Reds", 3, 1938)], "Yankees", [P("Yankees", 2, 1937)]),
 (1937, "Tigers", [P("Tigers", 4, 1938)], "Pirates", [P("Pirates", 4, 1937)]),
 (1937, "Reds", ["Peaches Davis"], "Bees", ["Gus Suhr"]),
 # ---- 1938 ----
 (1938, "Indians", [P("Indians", 4, 1938)], "Athletics", [P("Athletics", 4, 1939)]),
 (1938, "Cardinals", [P("Tigers", 1, 1938)], "Indians", [P("Indians", 1, 1939)]),
 (1938, "Reds", ["Gus Suhr"], "Pirates", ["Burgess Whitehead"]),
 (1938, "Reds", ["Beau Bell"], "Indians", [P("Indians", 3, 1938)]),
 (1938, "Reds", [P("Reds", 4, 1938), P("Reds", 3, 1939)], "Athletics", ["the Athletics 4th Round Pick in 1938 (4.01)"]),
 (1938, "Yankees", ["Lefty Mills", P("Yankees", 1, 1939), P("Yankees", 3, 1940)], "Red Sox", ["Buddy Myer", "Lefty Grove", P("Red Sox", 3, 1939), P("Red Sox", 1, 1940)]),
 (1938, "Tigers", ["Hank Greenberg"], "Pirates", [P("Pirates", 1, 1939), P("Pirates", 2, 1940)]),
 # ---- 1939 ----
 (1939, "Tigers", ["Charlie Gehringer"], "Athletics", [P("Bees", 2, 1939)]),
 (1939, "Indians", [P("Indians", 1, 1940)], "Tigers", [P("Tigers", 1, 1939)]),
 (1939, "Tigers", [P("Tigers", 2, 1940), P("Tigers", 1, 1941)], "Dodgers", [P("Dodgers", 1, 1939)]),
 (1939, "Tigers", ["the better of the Tigers' and Indians' 1st Round Picks in 1940", P("Tigers", 5, 1940)], "Cardinals", ["the Cardinals 1st Round Pick in 1939 (1.10)"]),
 (1939, "Athletics", ["Bill Nicholson"], "Phillies", ["Kirby Higbe"]),
 (1939, "Phillies", ["Wally Berger"], "Dodgers", ["Gabby Hartnett"]),
 (1939, "Reds", [P("Reds", 3, 1940)], "Athletics", [P("Reds", 3, 1939)]),
 (1939, "Reds", ["Lee Grissom", "Joe Beggs"], "Athletics", ["Bob Johnson"]),
 # ---- 1940 ----
 (1940, "Indians", ["Joe Cronin"], "Phillies", [P("Phillies", 2, 1940)]),
 (1940, "Tigers", ["Atley Donald", P("Tigers", 3, 1940), P("Tigers", 2, 1942)], "Bees", [P("Bees", 1, 1940)]),
 (1940, "White Sox", ["the White Sox 1st Round Pick in 1940 (1.02)"], "Indians", ["Ray Mack", P("Indians", 1, 1942), P("Indians", 2, 1942)]),
 (1940, "Athletics", [P("Athletics", 1, 1940)], "Pirates", ["Max Butcher", "Jimmy Brown", P("Pirates", 3, 1941)]),
 (1940, "Indians", [P("Indians", 1, 1941)], "Phillies", [P("Phillies", 1, 1940)]),
 (1940, "Yankees", [P("Yankees", 1, 1940), P("Red Sox", 1, 1940)], "Red Sox", [P("Red Sox", 1, 1941), P("Red Sox", 1, 1942)]),
 (1940, "Indians", ["Hal Trosky"], "Pirates", ["Hugh Mulcahy"]),
 (1940, "Red Sox", ["Dom Dimaggio", P("Red Sox", 2, 1941)], "Yankees", [P("Red Sox", 1, 1941), P("Red Sox", 1, 1942)]),
 (1940, "Tigers", ["Syl Johnson", "Ken Zeppelin"], "Pirates", ["Ryan Deady", "the AAA prospect Bobby Sterling", P("Pirates", 3, 1942)]),
 (1940, "Dodgers", ["Billy Jurges"], "Tigers", [P("Tigers", 3, 1942)]),
 (1940, "Pirates", [P("Pirates", 1, 1942), P("Pirates", 4, 1942), P("Pirates", 3, 1943)], "Dodgers", ["the Dodgers 1st Round Pick in 1941 (1.02)", P("Dodgers", 4, 1943)]),
 # ---- 1941 ----
 (1941, "Tigers", [P("Tigers", 1, 1943)], "Dodgers", ["the Dodgers 1st Round Pick in 1941 (1.03)"]),
 (1941, "Tigers", ["Don Kolloway", P("Tigers", 1, 1942)], "Pirates", ["Howie Pollet", "Frankie Gustine", P("Tigers", 2, 1943)]),
 (1941, "White Sox", ["a White Sox 2nd Round Pick in 1941", P("White Sox", 2, 1942), P("White Sox", 1, 1941)], "Reds", [P("Reds", 1, 1941)]),
 (1941, "Yankees", ["the Yankees 2nd Round Picks in 1941 (2.04 and 2.08)"], "Dodgers", ["the Dodgers 2nd Round Pick in 1941 (2.02)"]),
 # ---- 1942 ----
 (1942, "Pirates", [P("Pirates", 1, 1942)], "White Sox", [P("White Sox", 1, 1943), P("White Sox", 4, 1942)]),
 # ---- 1943 ----
 (1943, "Reds", [P("Reds", 3, 1943), P("Reds", 2, 1945)], "Pirates", [P("Pirates", 2, 1943)]),
 (1943, "White Sox", ["Ray Mack", P("White Sox", 2, 1944)], "Braves", ["Billy Herman"]),
 (1943, "Yankees", ["Spud Chandler", P("Yankees", 4, 1944)], "Phillies", [P("Phillies", 1, 1944)]),
 # ---- 1944 ----
 (1944, "Dodgers", ["Mel Ott", P("Dodgers", 5, 1945)], "Pirates", ["Vince Dimaggio", P("Pirates", 2, 1945), P("Pirates", 3, 1945)]),
 # ---- 1945 ----
 (1945, "Dodgers", [P("Dodgers", 1, 1945)], "Cardinals", [P("Cardinals", 1, 1947)]),
 (1945, "Dodgers", [P("Dodgers", 1, 1946)], "Indians", [P("Indians", 1, 1947)]),
 (1945, "Giants", ["Eddie Mayo"], "Reds", [P("Reds", 3, 1947)]),
 (1945, "Tigers", [P("Tigers", 3, 1946)], "Yankees", ["George Myatt"]),
 (1945, "Indians", ["Thornton Lee"], "White Sox", [P("White Sox", 2, 1946)]),
 (1945, "Indians", [P("Indians", 2, 1946)], "Giants", ["Mort Cooper"]),
 (1945, "Indians", ["Jeff Heath"], "Athletics", [P("Athletics", 3, 1946)]),
 (1945, "Pirates", ["Andy Hansen", "Jimmy Bloodworth", "the injured Mickey Witek", P("Pirates", 1, 1946), P("Pirates", 3, 1946), P("Pirates", 2, 1947), P("Pirates", 1, 1948)],
        "Giants", ["Mickey Haefner", P("Giants", 1, 1946), P("Giants", 4, 1948)]),
 # ---- 1946 ----
 (1946, "Cardinals", ["the Cardinals 1st Round Pick in 1946 (1.04)", P("Cardinals", 2, 1947), P("Cardinals", 2, 1948)], "Yankees", ["the Yankees 1st Round Pick in 1946 (1.02)"]),
 (1946, "Tigers", ["Charlie Keller"], "Red Sox", [P("Red Sox", 2, 1947)]),
 # ---- 1947 ----
 (1947, "Pirates", [P("Pirates", 1, 1947)], "Tigers", [P("Tigers", 1, 1949)]),
 (1947, "Phillies", [P("Phillies", 1, 1947)], "Tigers", [P("Tigers", 1, 1948)]),
 (1947, "Indians", [P("Indians", 1, 1948)], "Giants", [P("Giants", 2, 1947)]),
 (1947, "Giants", [P("Pirates", 2, 1947), P("Reds", 3, 1947)], "Yankees", [P("Cardinals", 2, 1947), P("Yankees", 6, 1947)]),
 # ---- 1948 ----
 (1948, "Dodgers", [P("Dodgers", 1, 1950)], "Yankees", [P("Yankees", 1, 1948)]),
 (1948, "Phillies", ["Peanuts Lowrey", "the Tigers 1st Round Pick in 1948 (1.03)", "the Phillies 1st Round Pick in 1948 (1.06)", P("Phillies", 2, 1949)],
        "Giants", ["the 1st Round Picks in 1948 at 1.01 and 1.12 (from the Pirates)"]),
 (1948, "Pirates", [P("Tigers", 1, 1949)], "Tigers", [P("Tigers", 1, 1950)]),
 (1948, "Tigers", [P("Tigers", 1, 1949)], "Giants", ["the Giants 1st Round Pick in 1948 (1.09)"]),
 (1948, "Tigers", ["the Giants 1st Round Pick in 1948 (1.09)"], "White Sox", ["Luke Appling", P("White Sox", 3, 1948)]),
 (1948, "Reds", [P("Reds", 2, 1949), P("Reds", 2, 1950)], "Giants", ["the Giants 2nd Round Pick in 1948"]),
 (1948, "Yankees", ["the Yankees 2nd Round Pick in 1948 (2.04)"], "Phillies", ["the 2nd Round Picks in 1948 at 2.06 and 2.11"]),
 (1948, "Tigers", ["Barney McCosky"], "Indians", [P("Indians", 2, 1949)]),
 (1948, "Pirates", [P("Pirates", 2, 1949)], "White Sox", ["Rex Barney", "Jess Dobernic"]),
 (1948, "Tigers", [P("Pirates", 3, 1949, "")], "Pirates", ["Dick Wakefield"]),
 # ---- 1949 ----
 (1949, "Dodgers", ["Eddie Stanky", P("Dodgers", 1, 1949), P("Dodgers", 1, 1951)], "Giants", ["the Giants 1st Round Pick in 1949 (1.01)"]),
 (1949, "Phillies", [P("Phillies", 2, 1951)], "Giants", ["the Phillies 2nd Round Pick in 1949 (2.12)"]),
 # ---- 1950 ----
 (1950, "Dodgers", ["Gil Coan", P("Dodgers", 1, 1952)], "Indians", ["Willie Jones"]),
 (1950, "Giants", [P("Giants", 1, 1950)], "Indians", [P("Indians", 1, 1952)]),
 (1950, "Dodgers", ["Sam Dente"], "Tigers", [P("Tigers", 2, 1950)]),
 (1950, "Pirates", [P("Tigers", 1, 1950)], "Indians", [P("Indians", 1, 1951)]),
 # ---- 1951 ----
 (1951, "Phillies", ["Russ Meyer"], "Dodgers", ["Randy Jackson"]),
 (1951, "Tigers", [P("Tigers", 1, 1951)], "Yankees", [P("Yankees", 1, 1952), P("Yankees", 3, 1952)]),
 (1951, "Pirates", ["the Pirates 1st Round Pick in 1951 (1.02)", P("Pirates", 4, 1952)], "White Sox", [P("White Sox", 1, 1951), P("White Sox", 2, 1952)]),
 (1951, "Giants", [P("Dodgers", 1, 1951)], "Pirates", [P("Pirates", 1, 1953)]),
 (1951, "Phillies", [P("Phillies", 1, 1951)], "Yankees", ["Bob Porterfield", P("Yankees", 2, 1951)]),
 (1951, "Yankees", ["Ray Scarborough", P("Yankees", 1, 1951), P("Yankees", 1, 1953)], "Browns", [P("Browns", 1, 1951)]),
 (1951, "Reds", ["the Reds 1st Round Pick in 1951 (1.03)"], "Yankees", ["Jackie Jensen", "the Yankees 1st Round Pick in 1951 (1.04)", P("Yankees", 2, 1953)]),
 (1951, "Dodgers", [P("Dodgers", 2, 1951), P("Dodgers", 2, 1953)], "Reds", [P("Reds", 2, 1951)]),
 (1951, "Pirates", ["Ralph Kiner"], "Red Sox", [P("Red Sox", 1, 1952)]),
 # ---- 1952 ----
 (1952, "Tigers", [P("Tigers", 1, 1953), P("Tigers", 2, 1953), P("Tigers", 3, 1953)], "White Sox", [P("White Sox", 1, 1952)]),
 (1952, "Reds", ["Alex Kellner"], "Browns", ["the Browns pick on the clock in the 1952 Draft"]),
 # ---- 1953 ----
 (1953, "Reds", ["the Reds 1st Round Pick in 1953 (1.02)"], "Browns", ["Enos Slaughter", P("Browns", 1, 1954), P("Browns", 2, 1954)]),
 (1953, "Dodgers", ["Andy Pafko", P("Dodgers", 1, 1954), P("Dodgers", 2, 1954)], "Giants", ["the Giants 1st Round Pick in 1953"]),
 (1953, "White Sox", ["Salvatore Dali", P("White Sox", 4, 1954)], "Pirates", ["Bob Hooper"]),
 # ---- 1954 ----
 (1954, "Tigers", [P("Tigers", 1, 1956)], "Giants", [P("Giants", 1, 1954)]),
 (1954, "Dodgers", ["Johnny Klippstein"], "Reds", ["Whitey Lockman"]),
 (1954, "Cardinals", [P("Cardinals", 1, 1954)], "Reds", [P("Reds", 1, 1955)]),
 (1954, "Phillies", [P("Phillies", 2, 1954)], "Pirates", [P("Pirates", 2, 1956)]),
 (1954, "Pirates", ["Gene Baker"], "Phillies", [P("Phillies", 2, 1955), P("Phillies", 6, 1954)]),
 (1954, "Dodgers", ["Whitey Lockman", "the Dodgers 3rd Round Pick in 1954 (3.07)"], "Orioles", ["the Orioles 3rd Round Pick in 1954 (3.01)"]),
 (1954, "Pirates", ["George Strickland"], "Phillies", [P("Phillies", 4, 1954)]),
 # ---- 1955 ----
 (1955, "Pirates", [P("Pirates", 1, 1957)], "Giants", [P("Pirates", 1, 1956)]),
 (1955, "Cardinals", ["Tom Poholsky", "the Cardinals 1st Round Pick in 1955 (1.07)", P("Cardinals", 1, 1957)], "Yankees", ["the Yankees 1st Round Pick in 1955 (1.03)"]),
 (1955, "Red Sox", [P("Red Sox", 1, 1955)], "Tigers", [P("Tigers", 1, 1957)]),
 (1955, "Giants", [P("Giants", 2, 1955)], "Phillies", [P("Phillies", 2, 1957)]),
 (1955, "Redlegs", ["Bob Buhl", "Herm Wehmeier"], "Orioles", [P("Orioles", 1, 1956)]),
 # ---- 1956 ----
 (1956, "Tigers", ["Eddie Yost"], "Giants", ["Carl Furillo", "Billy Gardner", "Bill Sarni"]),
 (1956, "Pirates", [P("Pirates", 1, 1956), P("Pirates", 3, 1957)], "Cardinals", ["the Cardinals 2nd Round Pick in 1956 (2.01)", P("Cardinals", 2, 1957)]),
 (1956, "Tigers", [P("Tigers", 1, 1958), P("Tigers", 2, 1956)], "Giants", [P("Tigers", 1, 1956), P("Giants", 3, 1958)]),
 (1956, "Giants", ["Alvin Dark", "Danny O'Connell"], "Orioles", ["Dale Long"]),
 (1956, "Redlegs", ["Ted Kluszewski"], "Orioles", ["Clint Courtney"]),
 (1956, "White Sox", ["Chico Carrasquel"], "Yankees", [P("Yankees", 5, 1958)]),
 # ---- 1957 ----
 (1957, "Phillies", [P("Phillies", 4, 1959)], "Pirates", [P("Pirates", 5, 1957)]),
 (1957, "Senators", [P("Senators", 2, 1958)], "Redlegs", [P("Redlegs", 2, 1957)]),
 (1957, "Redlegs", ["the Redlegs 1st Round Pick in 1957 (1.03)"], "Orioles", [P("Orioles", 1, 1958)]),
 (1957, "Pirates", ["Jerry Lynch", P("Pirates", 3, 1958)], "Giants", [P("Giants", 2, 1957)]),
 # ---- 1958 ----
 (1958, "Pirates", ["Hank Foiles", "the Pirates 1st Round Pick in 1958 (1.01)", P("Pirates", 2, 1959)],
        "Redlegs", ["Jackie Jensen", "the Redlegs 1st Round Pick in 1958 (1.05)", P("Senators", 2, 1958), P("Redlegs", 1, 1959)]),
 # ---- 1959 ----
 (1959, "Indians", [P("Indians", 1, 1960), P("Indians", 2, 1960)], "Phillies", [P("Phillies", 1, 1959), P("Phillies", 2, 1959)]),
 (1959, "Phillies", ["Jack Meyer", "Jim Owens", "Tito Francona"], "Senators", ["Earl Battey"]),
 (1959, "Pirates", [P("Pirates", 4, 1959)], "Phillies", [P("Phillies", 5, 1960)]),
 (1959, "Senators", ["Wes Covington", "the Indians 1st Round Pick in 1959 (1.03)"], "Orioles", ["the Orioles 1st Round Pick in 1959 (1.02)"]),
 (1959, "Phillies", ["Frank Sullivan"], "Red Sox", ["Eddie Kasko", P("Red Sox", 4, 1959)]),
 (1959, "Tigers", [P("Tigers", 1, 1960)], "Red Sox", [P("Red Sox", 1, 1959)]),
 (1959, "Reds", [P("Reds", 2, 1960)], "Dodgers", [P("Dodgers", 2, 1959)]),
 (1959, "Phillies", ["Vic Power"], "Indians", ["Leon Wagner"]),
 (1959, "Tigers", ["Billy Hoeft"], "Phillies", ["Gary Geiger"]),
 (1959, "Phillies", ["Lew Burdette", "Lee Maye"], "Pirates", ["Joey Jay", "Frank Thomas", P("Pirates", 1, 1960), P("Pirates", 2, 1960)]),
 # ---- 1960 ----
 (1960, "Reds", ["Curt Flood", "Bill Tuttle"], "Orioles", ["the Orioles 1st Round Pick in 1960 (1.03)"]),
 (1960, "Phillies", [P("Pirates", 2, 1960)], "Reds", ["Roy McMillan"]),
 (1960, "Reds", [P("Reds", 1, 1961)], "Red Sox", [P("Tigers", 1, 1960)]),
 (1960, "Senators", [P("Senators", 1, 1960)], "Phillies", [P("Phillies", 1, 1962)]),
 (1960, "Reds", ["Ernie Broglio"], "Orioles", [P("Orioles", 2, 1960)]),
 (1960, "Giants", ["Wayne Causey"], "Phillies", ["Richie Ashburn"]),
 (1960, "Giants", ["Ed Bailey", P("Giants", 3, 1961)], "Reds", [P("Reds", 2, 1962)]),
 (1960, "Phillies", ["Eddie Kasko", P("Phillies", 2, 1962)], "Pirates", ["Bobby Richardson"]),
 (1960, "Phillies", ["Ed Roebuck"], "Senators", [P("Senators", 5, 1960)]),
 (1960, "Phillies", ["Tony Taylor", "Don Lee", "Bennie Daniels", P("Phillies", 3, 1961)], "Indians", ["Mudcat Grant"]),
 (1960, "Phillies", ["Don Demeter", P("Phillies", 4, 1961), P("Phillies", 5, 1961)], "Orioles", ["Hal Woodeshick"]),
 # ---- 1961 ----
 (1961, "Indians", [P("Indians", 2, 1961)], "Reds", [P("Reds", 2, 1961), P("Reds", 3, 1962)]),
 (1961, "Pirates", [P("Pirates", 5, 1961)], "Indians", ["Don Buddin"]),
 (1961, "Dodgers", [P("Dodgers", 2, 1962)], "Yankees", ["the Yankees 2nd Round Pick in 1961"]),
 (1961, "Phillies", ["Leon Wagner", "Don Larsen"], "Orioles", ["Albie Pearson", P("Orioles", 3, 1961)]),
 (1961, "Phillies", ["Gordy Coleman", "Ron Kline", P("Phillies", 3, 1962), "the Phillies supplemental 3rd Round Pick in 1962"], "Red Sox", ["Hal Brown"]),
 # ---- 1962 ----
 (1962, "Dodgers", ["the Dodgers 1st Round Pick in 1962"], "Giants", [P("Giants", 1, 1962), P("Giants", 1, 1963), P("Giants", 2, 1963)]),
 (1962, "Tigers", [P("Tigers", 1, 1962)], "Twins", [P("Twins", 1, 1963, " (the Twins 2nd if it is 1.01)")]),
 (1962, "Reds", ["the Reds 1st Round Pick in 1962 (1.06)"], "Yankees", [P("Yankees", 2, 1962), P("Yankees", 1, 1963), P("Yankees", 3, 1963)]),
 (1962, "Reds", [P("Reds", 3, 1963)], "Red Sox", ["the Red Sox 3rd Round Pick in 1962 (3.01)"]),
 # ---- 1963 ----
 (1963, "Phillies", ["Robin Roberts", P("Phillies", 1, 1963)], "Colt .45s", [P("Colt .45s", 1, 1963)]),
 (1963, "Indians", [P("Indians", 1, 1963)], "Pirates", [P("Pirates", 1, 1964)]),
 (1963, "Dodgers", [P("Giants", 1, 1963)], "Red Sox", [P("Red Sox", 1, 1964)]),
 (1963, "Pirates", [P("Indians", 1, 1963)], "Reds", [P("Yankees", 1, 1963), P("Reds", 2, 1963)]),
 # ---- 1964 ----
 (1964, "Giants", ["the Giants 1st Round Pick in 1964 (1.03)"], "Reds", ["Ken Johnson", P("Reds", 1, 1964)]),
 (1964, "Cardinals", [P("Cardinals", 2, 1966)], "Giants", [P("Giants", 2, 1964)]),
 (1964, "Reds", ["Tony Cloninger"], "Colt .45s", [P("Colt .45s", 2, 1964)]),
 (1964, "Pirates", ["Dick Stuart", P("Pirates", 5, 1964)], "Colt .45s", [P("Colt .45s", 3, 1964), P("Colt .45s", 4, 1964)]),
 (1964, "Indians", [P("Indians", 3, 1965)], "Pirates", ["Vic Davalillo"]),
 # ---- 1965 ----
 (1965, "Indians", ["the Indians 1st Round Pick in 1965 (1.01)", P("Indians", 2, 1965)], "Reds", ["Hank Aaron", P("Reds", 1, 1965)]),
 (1965, "Dodgers", ["the Dodgers 1st Round Pick in 1965 (1.03)"], "Giants", ["Willie Mays", P("Giants", 2, 1965)]),
 (1965, "Dodgers", ["the Dodgers 2nd Round Pick in 1965 (2.03)"], "Reds", [P("Reds", 2, 1965), P("Reds", 2, 1966)]),
 (1965, "Phillies", ["Bobby Richardson"], "Dodgers", [P("Dodgers", 3, 1965)]),
 (1965, "Dodgers", ["the Dodgers pick on the clock in the 1965 Draft"], "Cardinals", [P("Cardinals", 1, 1966)]),
 (1965, "Giants", ["Joe Gibbon"], "Yankees", [P("Yankees", 2, 1966)]),
 (1965, "Phillies", ["Harmon Killebrew", P("Phillies", 1, 1966), P("Phillies", 1, 1967)], "Giants", ["the Giants 1st Round Pick in 1966 (1.01)"]),
 # ---- 1966 ----
 (1966, "Yankees", ["the Yankees 1st Round Pick in 1966 (1.02)"], "Dodgers", ["Ed Charles", P("Dodgers", 1, 1966), P("Cardinals", 1, 1966), P("Dodgers", 1, 1967)]),
 (1966, "Phillies", ["Ray Culp", "Danny Cater"], "Red Sox", ["George Scott"]),
 (1966, "Phillies", ["Jose Pagan", P("Phillies", 4, 1968)], "Twins", ["Ron Perranoski"]),
 # ---- 1967 ----
 (1967, "Twins", [P("Twins", 2, 1967), P("Twins", 4, 1967), P("Twins", 5, 1967), P("Twins", 1, 1968)], "Astros", [P("Astros", 1, 1967), P("Astros", 5, 1967)]),
 (1967, "Phillies", [P("Phillies", 2, 1967)], "Reds", ["Cookie Rojas"]),
 (1967, "Twins", [P("Astros", 1, 1967)], "Mets", [P("Mets", 1, 1967), P("Mets", 2, 1969)]),
 (1967, "Pilots", ["the Phillies 1st Round Pick in 1967 (1.01)"], "Red Sox", ["Luis Aparicio", "Carl Yastrzemski", P("Red Sox", 1, 1968), P("Red Sox", 1, 1969)]),
 (1967, "Pilots", ["Stu Miller"], "Dodgers", [P("Dodgers", 3, 1968)]),
 (1967, "Pilots", ["the Pilots 1st Round Pick in 1967 (1.03)"], "Cardinals", [P("Cardinals", 1, 1967), P("Cardinals", 1, 1969)]),
 (1967, "Cardinals", ["Mack Jones"], "Red Sox", [P("Red Sox", 3, 1967)]),
 # ---- 1968 ----
 (1968, "Reds", ["Ernie Banks"], "Mets", [P("Mets", 3, 1969)]),
 (1968, "Cardinals", ["Johnny Briggs"], "Mets", ["a Mets pick in the 1968 Draft"]),
 # ---- 1969 ----
 (1969, "Cardinals", ["Willie Davis"], "Mets", ["Tommy John"]),
 (1969, "Astros", ["the Astros 4th Round Pick in 1969 (4.06)"], "Pirates", ["Bob Oliver"]),
 # ---- 1970 ----
 (1970, "Tigers", [P("Tigers", 1, 1970), P("Tigers", 5, 1970)], "Indians", [P("Indians", 2, 1970), P("Indians", 3, 1970), P("Indians", 4, 1970)]),
 (1970, "Phillies", ["the Phillies 1st Round Pick in 1970 (1.03)"], "Cardinals", ["Rick Wise"]),
 (1970, "Cardinals", ["Orlando Cepeda", "Bob Locker", P("Cardinals", 1, 1970)], "Mets", [P("Mets", 1, 1970), P("Mets", 4, 1970)]),
 (1970, "Mets", ["the Cardinals 1st Round Pick in 1970 (1.08)"], "Royals", ["the Royals 1st Round Pick in 1970 (1.16)", P("Royals", 2, 1971)]),
 (1970, "Red Sox", [P("Red Sox", 1, 1970)], "Reds", ["Vada Pinson"]),
 (1970, "Pilots", [P("Pilots", 1, 1970)], "Angels", [P("Angels", 2, 1970), P("Angels", 1, 1971)]),
 (1970, "Yankees", ["Lou Piniella"], "Tigers", ["the Tigers 2nd Round Pick in 1970 (2.01)"]),
 # ---- 1971 ----
 (1971, "Reds", ["Hal McRae", P("Reds", 1, 1971)], "Royals", ["the Royals 1st Round Pick in 1971 (1.04)"]),
 (1971, "Reds", ["Tommy Harper"], "Dodgers", [P("Dodgers", 2, 1971)]),
 (1971, "Pilots", ["the Angels 1st Round Pick in 1971"], "Indians", ["Manny Mota"]),
 (1971, "Twins", [P("Twins", 2, 1971)], "Reds", [P("Reds", 4, 1971), P("Reds", 2, 1973)]),
 (1971, "Dodgers", ["Enzo Hernandez"], "Yankees", ["Pete Mikkelsen", P("Yankees", 3, 1973)]),
 # ---- 1972 ----
 (1972, "Cardinals", [P("Cardinals", 1, 1972)], "Red Sox", [P("Red Sox", 1, 1974)]),
 (1972, "Reds", ["Willie Crawford", "Frank Robinson", "Bob Bailey", P("Reds", 1, 1973)], "Angels", ["the Angels 1st Round Pick in 1972 (1.01)"]),
 (1972, "Reds", ["Leo Cardenas", "the 1st Round Pick in 1972 (1.01)"], "Giants", ["the Giants 1st Round Pick in 1972 (1.02)", P("Giants", 1, 1973)]),
 (1972, "Mets", ["the Mets 1st Round Pick in 1972 (1.04)"], "Phillies", ["Dave Cash"]),
 (1972, "Phillies", ["Jose Cardenal", "the Phillies 4th Round Pick in 1972 (4.09)"], "Reds", ["Johnny Edwards", "the Reds 3rd Round Pick in 1972 (3.10)"]),
 (1972, "Reds", ["Ted Abernathy"], "Red Sox", ["Tim McCarver"]),
]

ALT = {"Dodgers": ["Robins"], "Robins": ["Dodgers"], "Braves": ["Bees"], "Bees": ["Braves"], "Reds": ["Redlegs"],
       "Redlegs": ["Reds"], "Athletics": [], "Colt .45s": ["Astros"], "Astros": ["Colt .45s"], "Phillies": ["Blue Jays"]}


def era(nick, season, eras):
    for n in [nick] + ALT.get(nick, []):
        m = [e for e in eras_for(season, eras) if e["FranchiseName"].endswith(" " + n)]
        if len(m) == 1:
            return m[0]
    raise SystemExit(f"{season}: can't place team '{nick}'")


def is_player(x):
    return not (x.startswith("the ") or x.startswith("a ") or x.startswith("$"))


def join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def main():
    eras = list(csv.DictReader(open(os.path.join(DATA, "franchises.csv"), encoding="utf-8")))
    known = set()
    for f in ("batting.csv", "pitching.csv"):
        for y in range(1919, 1972):
            p = os.path.join(DATA, str(y), f)
            for r in csv.DictReader(open(p, encoding="utf-8")):
                last, _, first = r["Player"].partition(",")
                known.add(f"{first.strip()} {last.strip()}")
    for y in range(1919, 1972):
        p = os.path.join(DATA, str(y), "draft.csv")
        if os.path.exists(p):
            known |= {r["Player"] for r in csv.DictReader(open(p, encoding="utf-8"))}
    texts, moves, unknown = defaultdict(list), defaultdict(list), []
    for season, a, give, b, get in T:
        ea, eb = era(a, season, eras), era(b, season, eras)
        if get:
            texts[season].append(f"{ea['FranchiseName']} trade {join(give)} to the {eb['FranchiseName']} for {join(get)}.")
        else:
            texts[season].append(f"{ea['FranchiseName']} trade {join(give)} to the {eb['FranchiseName']}.")
        for src, dst, items in ((ea, eb, give), (eb, ea, get)):
            for x in items:
                if not is_player(x):
                    continue
                if x in known:
                    moves[season].append({"Season": season, "FromTeamAbbr": src["Abbr"], "ToTeamAbbr": dst["Abbr"], "Player": x, "Pending": ""})
                else:
                    unknown.append((season, x))
    for season in sorted(texts):
        d = os.path.join(DATA, str(season))
        json.dump(texts[season], open(os.path.join(d, "pick_trades.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        with open(os.path.join(d, "trades.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["Season", "FromTeamAbbr", "ToTeamAbbr", "Player", "Pending"])
            w.writeheader(); w.writerows(moves[season])
    print(f"{sum(len(v) for v in texts.values())} trades in {len(texts)} seasons, {sum(len(v) for v in moves.values())} player moves")
    for s, x in unknown:
        print("no stats (left as plain text):", s, x)


if __name__ == "__main__":
    main()
