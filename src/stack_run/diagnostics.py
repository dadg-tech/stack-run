import re

ERROR = re.compile(rb"^\s*(?:FAIL(?:ED)?\b|ERROR\b|E +|not ok |\xe2\x9c\x96|[A-Za-z.]+(?:Error|Exception):|.*\berror TS\d+:)", re.I)


def excerpts(log, start, end, budget):
    if budget < 64 or end <= start:
        return b""
    log.seek(0)
    line, at_start = 1, True
    matches = {}
    used = 0
    while log.tell() < end:
        pos = log.tell()
        chunk = log.readline(4096)
        if not chunk:
            break
        if at_start and start <= pos:
            clean = re.sub(rb"\x1b\[[0-9;]*m", b"", chunk).strip()
            if ERROR.search(clean):
                key = clean[:320]
                if key in matches:
                    matches[key][1] += 1
                elif used + 32 < budget:
                    matches[key] = [line, 1]
                    used += 32 + len(key)
        at_start = chunk.endswith(b"\n") and log.tell() <= end
        line += int(at_start)
    parts = [b"\nL%d " % num + msg + (b" (x%d)" % count if count > 1 else b"")
             for msg, (num, count) in matches.items()]
    if not parts and line > 1 and end - start > budget:
        log.seek((start + end - budget) // 2)
        return b"\n[middle]\n" + log.read(budget - 10)
    return b"".join(parts)[:budget]
