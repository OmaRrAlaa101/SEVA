# smtp_verify.py
import dns.resolver
import smtplib
import socket

def mx_lookup(domain):
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        mx_hosts = [r.exchange.to_text(omit_final_dot=True) for r in answers]
        return mx_hosts
    except Exception as e:
        return []

def verify_smtp(address, mx_host, from_address="verify@seva.local", timeout=10):
    try:
        server = smtplib.SMTP(timeout=timeout)
        server.connect(mx_host)
        server.helo(server.local_hostname)  # identify ourselves
        server.mail(from_address)
        code, resp = server.rcpt(address)
        server.quit()
        # 250 typically means accepted, 550 rejected
        return code, resp.decode() if isinstance(resp, bytes) else str(resp)
    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPHeloError) as e:
        return None, str(e)
    except (socket.timeout, OSError) as e:
        return None, str(e)

def verify_email(address):
    domain = address.split("@")[-1]
    mxs = mx_lookup(domain)
    if not mxs:
        return {"address": address, "mx": [], "deliverable": False, "reason": "no_mx"}
    for mx in mxs:
        code, resp = verify_smtp(address, mx)
        if code and str(code).startswith("2"):
            return {"address": address, "mx": mxs, "deliverable": True, "reason": resp}
    return {"address": address, "mx": mxs, "deliverable": False, "reason": "rejected_or_unknown"}
