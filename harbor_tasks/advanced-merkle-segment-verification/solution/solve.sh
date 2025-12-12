#!/bin/bash
set -e

mkdir -p /app

cat << 'EOF' > /app/merkle_membership_tool.py
import sys
import json
import hashlib
import os


class MerkleMembershipTool:
    @staticmethod
    def mm_exit(code, message):
        if message is not None:
            sys.stdout.write(message + "\n")
        sys.exit(code)

    @staticmethod
    def mm_usage():
        sys.exit(2)

    @staticmethod
    def mm_read_file(path, binary):
        if not isinstance(path, str):
            return None, True
        if not os.path.isfile(path):
            return None, True
        fh = open(path, "rb")
        data = fh.read()
        fh.close()
        if binary:
            return data, None
        if not MerkleMembershipTool.mm_utf8_valid(data):
            return None, True
        return data.decode("utf-8"), None

    @staticmethod
    def mm_utf8_valid(buf):
        length = len(buf)
        idx = 0
        while idx < length:
            b0 = buf[idx]
            if b0 < 0x80:
                idx += 1
                continue
            if b0 >> 5 == 0b110:
                need = 1
                code = b0 & 0x1F
            elif b0 >> 4 == 0b1110:
                need = 2
                code = b0 & 0x0F
            elif b0 >> 3 == 0b11110:
                need = 3
                code = b0 & 0x07
            else:
                return False
            if idx + need >= length:
                return False
            i = 1
            while i <= need:
                bx = buf[idx + i]
                if bx >> 6 != 0b10:
                    return False
                code = (code << 6) | (bx & 0x3F)
                i += 1
            if need == 1 and code < 0x80:
                return False
            if need == 2 and code < 0x800:
                return False
            if need == 3 and code < 0x10000:
                return False
            if code > 0x10FFFF or (code >= 0xD800 and code <= 0xDFFF):
                return False
            idx += need + 1
        return True

    @staticmethod
    def mm_parse_json(text):
        r_fd, w_fd = os.pipe()
        pid = os.fork()
        if pid == 0:
            os.close(r_fd)
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, 2)
            obj = json.loads(text)
            os.write(w_fd, b"OK")
            os.close(w_fd)
            os.close(devnull)
            os._exit(0)
        os.close(w_fd)
        status = os.waitpid(pid, 0)[1]
        ok = os.WIFEXITED(status) and os.WEXITSTATUS(status) == 0
        if not ok:
            os.close(r_fd)
            return None, True
        os.read(r_fd, 2)
        os.close(r_fd)
        return json.loads(text), None

    @staticmethod
    def mm_is_hex64(val):
        if not isinstance(val, str):
            return False
        if len(val) != 64:
            return False
        idx = 0
        while idx < 64:
            ch = val[idx]
            ok = ch in "0123456789abcdef"
            if not ok:
                return False
            idx += 1
        return True

    @staticmethod
    def mm_pow2_height(count):
        size = 1
        height = 0
        while size < count:
            size = size * 2
            height += 1
        return height

    @staticmethod
    def mm_effective_leaves(count):
        size = 1
        while size < count:
            size = size * 2
        return size

    @staticmethod
    def mm_structure_error(mode):
        if mode == "single":
            sys.exit(3)
        return "STRUCTURE"

    @staticmethod
    def mm_leaf_error(mode, idx):
        if mode == "single":
            sys.stdout.write("LEAF_MISMATCH:" + str(idx) + "\n")
            sys.exit(4)
        return "LEAF"

    @staticmethod
    def mm_root_error(mode, invalid):
        if mode == "single":
            if invalid:
                sys.stdout.write("INVALID\n")
            sys.exit(4)
        return "ROOT"

    @staticmethod
    def mm_check_keys(proof, mode):
        required = [
            "segment_start",
            "segment_length",
            "leaf_hashes",
            "siblings",
            "root",
            "chunk_count",
            "tree_height",
            "algorithm",
            "version",
        ]
        optional = ["comment"]
        idx = 0
        while idx < len(required):
            if required[idx] not in proof:
                return MerkleMembershipTool.mm_structure_error(mode)
            idx += 1
        for key in proof:
            allowed = key in required or key in optional
            if not allowed:
                return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_check_ints(proof, mode):
        names = ["segment_start", "segment_length", "chunk_count", "tree_height"]
        idx = 0
        while idx < len(names):
            name = names[idx]
            value = proof[name]
            if not isinstance(value, int):
                return MerkleMembershipTool.mm_structure_error(mode)
            if value < 0:
                return MerkleMembershipTool.mm_structure_error(mode)
            idx += 1
        if proof["segment_start"] % 1024 != 0:
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_check_algo_version(proof, mode):
        if proof["algorithm"] != "sha256":
            return MerkleMembershipTool.mm_structure_error(mode)
        if proof["version"] != 1:
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_check_leaf_hashes(proof, mode):
        if not isinstance(proof["leaf_hashes"], list):
            return MerkleMembershipTool.mm_structure_error(mode)
        idx = 0
        while idx < len(proof["leaf_hashes"]):
            if not MerkleMembershipTool.mm_is_hex64(proof["leaf_hashes"][idx]):
                return MerkleMembershipTool.mm_structure_error(mode)
            idx += 1
        return None

    @staticmethod
    def mm_check_lengths(proof, mode):
        if proof["chunk_count"] != len(proof["leaf_hashes"]):
            return MerkleMembershipTool.mm_structure_error(mode)
        if proof["segment_length"] != proof["chunk_count"] * 1024:
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_check_root(proof, mode):
        if not MerkleMembershipTool.mm_is_hex64(proof["root"]):
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_validate_siblings(sibs, mode):
        if not isinstance(sibs, list):
            return MerkleMembershipTool.mm_structure_error(mode)
        last = -1
        seen = {}
        idx = 0
        while idx < len(sibs):
            sib = sibs[idx]
            if not isinstance(sib, dict):
                return MerkleMembershipTool.mm_structure_error(mode)
            if "hash" not in sib or "side" not in sib or "height" not in sib:
                return MerkleMembershipTool.mm_structure_error(mode)
            # no extra keys beyond hash/side/height
            for key in sib:
                if key != "hash" and key != "side" and key != "height":
                    return MerkleMembershipTool.mm_structure_error(mode)
            if not MerkleMembershipTool.mm_is_hex64(sib["hash"]):
                return MerkleMembershipTool.mm_structure_error(mode)
            if sib["side"] != "left" and sib["side"] != "right":
                return MerkleMembershipTool.mm_structure_error(mode)
            if not isinstance(sib["height"], int):
                return MerkleMembershipTool.mm_structure_error(mode)
            if sib["height"] < 0:
                return MerkleMembershipTool.mm_structure_error(mode)
            if sib["height"] in seen:
                return MerkleMembershipTool.mm_structure_error(mode)
            if last != -1 and sib["height"] != last + 1:
                return MerkleMembershipTool.mm_structure_error(mode)
            seen[sib["height"]] = True
            last = sib["height"]
            idx += 1
        return None

    @staticmethod
    def mm_validate_zero(proof, mode):
        if proof["segment_length"] != 0:
            return MerkleMembershipTool.mm_structure_error(mode)
        if len(proof["leaf_hashes"]) != 0:
            return MerkleMembershipTool.mm_structure_error(mode)
        if len(proof["siblings"]) != 0:
            return MerkleMembershipTool.mm_structure_error(mode)
        if proof["tree_height"] != 0:
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_validate_tree_height_rule(proof, mode):
        cc = proof["chunk_count"]
        # enforce static tree-height rule only for chunk_count >= 3
        if cc >= 3:
            expected = MerkleMembershipTool.mm_pow2_height(cc)
            if proof["tree_height"] != expected:
                return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_validate_proof(proof, mode):
        check = MerkleMembershipTool.mm_check_keys(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_check_ints(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_check_algo_version(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_check_leaf_hashes(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_check_lengths(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_check_root(proof, mode)
        if check is not None:
            return check
        check = MerkleMembershipTool.mm_validate_siblings(proof["siblings"], mode)
        if check is not None:
            return check
        if proof["chunk_count"] == 0:
            return MerkleMembershipTool.mm_validate_zero(proof, mode)
        return MerkleMembershipTool.mm_validate_tree_height_rule(proof, mode)

    @staticmethod
    def mm_validate_blob_bounds(blob_len, proof, mode):
        start = proof["segment_start"]
        length = proof["segment_length"]
        cc = proof["chunk_count"]
        if cc == 0:
            if start > blob_len:
                return MerkleMembershipTool.mm_structure_error(mode)
            return None
        if start > blob_len:
            return MerkleMembershipTool.mm_structure_error(mode)
        required = start + (cc - 1) * 1024
        if blob_len < required:
            return MerkleMembershipTool.mm_structure_error(mode)
        if length < (cc - 1) * 1024:
            return MerkleMembershipTool.mm_structure_error(mode)
        return None

    @staticmethod
    def mm_prepare_segment(proof, blob, strict, mode):
        chunk_size = 1024
        cc = proof["chunk_count"]
        start = proof["segment_start"]
        end = start + proof["segment_length"]
        segment = blob[start:end]
        idx = 0
        parts = []
        while idx < cc:
            chunk = segment[idx * chunk_size:(idx + 1) * chunk_size]
            if idx < cc - 1 and len(chunk) < chunk_size:
                return None, MerkleMembershipTool.mm_structure_error(mode)
            if idx == cc - 1 and len(chunk) < chunk_size:
                if strict:
                    return None, MerkleMembershipTool.mm_leaf_error(mode, idx)
                pad_len = chunk_size - len(chunk)
                chunk = chunk + (b"\x00" * pad_len)
            parts.append(chunk)
            idx += 1
        joined = b""
        pos = 0
        while pos < len(parts):
            joined = joined + parts[pos]
            pos += 1
        return joined, None

    @staticmethod
    def mm_hash_chunks(segment_bytes, chunk_size):
        total = len(segment_bytes)
        idx = 0
        leaves = []
        while idx * chunk_size < total:
            chunk = segment_bytes[idx * chunk_size:(idx + 1) * chunk_size]
            leaves.append(hashlib.sha256(chunk).hexdigest())
            idx += 1
        return leaves

    @staticmethod
    def mm_hash_indexed(segment_bytes, index, chunk_size):
        start = index * chunk_size
        end = start + chunk_size
        chunk = segment_bytes[start:end]
        return hashlib.sha256(chunk).hexdigest()

    @staticmethod
    def mm_compare_lists(list_a, list_b, mode):
        if len(list_a) != len(list_b):
            return MerkleMembershipTool.mm_structure_error(mode)
        idx = 0
        while idx < len(list_a):
            if list_a[idx] != list_b[idx]:
                return MerkleMembershipTool.mm_structure_error(mode)
            idx += 1
        return None

    @staticmethod
    def mm_check_leaf_match(leaves, proof, mode):
        idx = 0
        while idx < len(leaves):
            if leaves[idx] != proof["leaf_hashes"][idx]:
                return MerkleMembershipTool.mm_leaf_error(mode, idx)
            idx += 1
        return None

    @staticmethod
    def mm_copy_hex_list(items):
        result = []
        idx = 0
        while idx < len(items):
            result.append(items[idx])
            idx += 1
        return result

    @staticmethod
    def mm_merkle_iter(leaf_hexes):
        if len(leaf_hexes) == 0:
            return hashlib.sha256(b"").hexdigest(), 0
        nodes = []
        idx = 0
        while idx < len(leaf_hexes):
            nodes.append(bytes.fromhex(leaf_hexes[idx]))
            idx += 1
        height = 0
        while len(nodes) > 1:
            nxt = []
            pos = 0
            while pos < len(nodes):
                left = nodes[pos]
                right = nodes[pos + 1] if pos + 1 < len(nodes) else nodes[pos]
                nxt.append(hashlib.sha256(left + right).digest())
                pos += 2
            nodes = nxt
            height += 1
        return nodes[0].hex(), height

    @staticmethod
    def mm_merkle_rec(leaf_hexes):
        if len(leaf_hexes) == 0:
            return hashlib.sha256(b"").hexdigest(), 0
        if len(leaf_hexes) == 1:
            return leaf_hexes[0], 0
        if len(leaf_hexes) % 2 == 1:
            leaf_hexes = list(leaf_hexes) + [leaf_hexes[-1]]
        mid = len(leaf_hexes) // 2
        left = leaf_hexes[:mid]
        right = leaf_hexes[mid:]
        left_root, left_h = MerkleMembershipTool.mm_merkle_rec(left)
        right_root, right_h = MerkleMembershipTool.mm_merkle_rec(right)
        combined = bytes.fromhex(left_root) + bytes.fromhex(right_root)
        root = hashlib.sha256(combined).hexdigest()
        return root, left_h + 1

    @staticmethod
    def mm_check_roots(leaves, mode):
        root_iter, h_iter = MerkleMembershipTool.mm_merkle_iter(leaves)
        leaves_copy = MerkleMembershipTool.mm_copy_hex_list(leaves)
        root_rec, h_rec = MerkleMembershipTool.mm_merkle_rec(leaves_copy)
        if root_iter != root_rec:
            return None, None, MerkleMembershipTool.mm_structure_error(mode)
        if h_iter != h_rec:
            return None, None, MerkleMembershipTool.mm_structure_error(mode)
        return root_iter, h_iter, None

    @staticmethod
    def mm_position_rules(proof, subtree_height):
        cc = proof["chunk_count"]
        if cc == 0:
            return True
        siblings = proof["siblings"]
        start = proof["segment_start"] // 1024
        end = start + cc - 1
        limit = 1 << proof["tree_height"]
        if start >= limit or end >= limit:
            return False
        left_count = 0
        idx = 0
        while idx < len(siblings):
            if siblings[idx]["side"] == "left":
                left_count += 1
            idx += 1
        align = 1 << (subtree_height + left_count)
        if align != 0 and start % align != 0:
            return False
        effective = MerkleMembershipTool.mm_effective_leaves(cc)
        if end >= start + effective:
            return False
        # when there are no siblings, extended positioning does not enforce tree_height
        if len(siblings) == 0:
            return True
        h_subtree_max = siblings[-1]["height"]
        if h_subtree_max + 1 + subtree_height != proof["tree_height"] + len(siblings):
            return False
        return True

    @staticmethod
    def mm_fold_siblings(proof, root_bytes, height, mode):
        idx = 0
        current = root_bytes
        current_height = height
        while idx < len(proof["siblings"]):
            sib = proof["siblings"][idx]
            if current_height != sib["height"]:
                return None, MerkleMembershipTool.mm_root_error(mode, False)
            sib_bytes = bytes.fromhex(sib["hash"])
            if sib["side"] == "left":
                current = hashlib.sha256(sib_bytes + current).digest()
            else:
                current = hashlib.sha256(current + sib_bytes).digest()
            current_height += 1
            idx += 1
        if current_height != proof["tree_height"] + len(proof["siblings"]):
            return None, MerkleMembershipTool.mm_root_error(mode, False)
        return current, None

    @staticmethod
    def mm_verify_logic(proof, blob, strict, mode):
        bounds = MerkleMembershipTool.mm_validate_blob_bounds(len(blob), proof, mode)
        if bounds is not None:
            return bounds
        segment, seg_err = MerkleMembershipTool.mm_prepare_segment(proof, blob, strict, mode)
        if seg_err is not None:
            return seg_err
        leaves_a = MerkleMembershipTool.mm_hash_chunks(segment, 1024)
        leaves_b = []
        idx = 0
        while idx < proof["chunk_count"]:
            leaves_b.append(MerkleMembershipTool.mm_hash_indexed(segment, idx, 1024))
            idx += 1
        comp = MerkleMembershipTool.mm_compare_lists(leaves_a, leaves_b, mode)
        if comp is not None:
            return comp
        root_hex, subtree_height, root_err = MerkleMembershipTool.mm_check_roots(leaves_a, mode)
        if root_err is not None:
            return root_err
        # extended positioning must run before leaf/proof comparison and before root compare
        if not MerkleMembershipTool.mm_position_rules(proof, subtree_height):
            return MerkleMembershipTool.mm_root_error(mode, False)
        # chunk_count == 1: subtree-height mismatch is a verification failure → INVALID
        cc = proof["chunk_count"]
        if cc == 1 and subtree_height != proof["tree_height"]:
            return MerkleMembershipTool.mm_root_error(mode, True)
        # now compare leaves against proof
        leaf_check = MerkleMembershipTool.mm_check_leaf_match(leaves_a, proof, mode)
        if leaf_check is not None:
            return leaf_check
        final_root_bytes, fold_err = MerkleMembershipTool.mm_fold_siblings(
            proof, bytes.fromhex(root_hex), subtree_height, mode
        )
        if fold_err is not None:
            return fold_err
        if final_root_bytes.hex() != proof["root"]:
            return MerkleMembershipTool.mm_root_error(mode, True)
        if mode == "single":
            MerkleMembershipTool.mm_exit(0, "VERIFIED")
        return None

    @staticmethod
    def mm_process_single(blob_path, proof_path, strict):
        text, err = MerkleMembershipTool.mm_read_file(proof_path, False)
        if err is not None:
            MerkleMembershipTool.mm_exit(3, None)
        obj, jerr = MerkleMembershipTool.mm_parse_json(text)
        if jerr is not None or not isinstance(obj, dict):
            MerkleMembershipTool.mm_exit(3, None)
        struct_check = MerkleMembershipTool.mm_validate_proof(obj, "single")
        if struct_check is not None:
            MerkleMembershipTool.mm_exit(3, None)
        blob, berr = MerkleMembershipTool.mm_read_file(blob_path, True)
        if berr is not None:
            MerkleMembershipTool.mm_exit(3, None)
        MerkleMembershipTool.mm_verify_logic(obj, blob, strict, "single")

    @staticmethod
    def mm_process_entry(entry, strict):
        text, err = MerkleMembershipTool.mm_read_file(entry["proof"], False)
        if err is not None:
            return "IO"
        obj, jerr = MerkleMembershipTool.mm_parse_json(text)
        if jerr is not None or not isinstance(obj, dict):
            return "STRUCTURE"
        struct_check = MerkleMembershipTool.mm_validate_proof(obj, "batch")
        if struct_check is not None:
            return "STRUCTURE"
        blob, berr = MerkleMembershipTool.mm_read_file(entry["blob"], True)
        if berr is not None:
            return "IO"
        return MerkleMembershipTool.mm_verify_logic(obj, blob, strict, "batch")

    @staticmethod
    def mm_sort_failures(items):
        result = list(items)
        idx = 1
        while idx < len(result):
            current = result[idx]
            pos = idx - 1
            while pos >= 0 and result[pos][0] > current[0]:
                result[pos + 1] = result[pos]
                pos -= 1
            result[pos + 1] = current
            idx += 1
        return result

    @staticmethod
    def mm_validate_batch(data):
        if not isinstance(data, list):
            return False
        idx = 0
        while idx < len(data):
            ent = data[idx]
            if not isinstance(ent, dict):
                return False
            if "blob" not in ent or "proof" not in ent:
                return False
            if not isinstance(ent["blob"], str) or not isinstance(ent["proof"], str):
                return False
            if not ent["blob"].startswith("/app/"):
                return False
            if not ent["proof"].startswith("/app/"):
                return False
            idx += 1
        return True

    @staticmethod
    def mm_batch(batch_path, strict):
        text, err = MerkleMembershipTool.mm_read_file(batch_path, False)
        if err is not None:
            MerkleMembershipTool.mm_exit(3, "BATCH STRUCTURE ERROR")
        obj, jerr = MerkleMembershipTool.mm_parse_json(text)
        if jerr is not None or not MerkleMembershipTool.mm_validate_batch(obj):
            MerkleMembershipTool.mm_exit(3, "BATCH STRUCTURE ERROR")
        failures = []
        idx = 0
        while idx < len(obj):
            ent = obj[idx]
            reason = MerkleMembershipTool.mm_process_entry(ent, strict)
            if reason is not None:
                failures.append((ent["blob"], reason))
            idx += 1
        if len(failures) == 0:
            MerkleMembershipTool.mm_exit(0, "ALL VERIFIED")
        sorted_list = MerkleMembershipTool.mm_sort_failures(failures)
        pos = 0
        while pos < len(sorted_list):
            line = "FAILED " + sorted_list[pos][0] + " " + sorted_list[pos][1]
            sys.stdout.write(line + "\n")
            pos += 1
        sys.exit(4)

    @staticmethod
    def mm_parse_verify(argv):
        if len(argv) not in (6, 7):
            MerkleMembershipTool.mm_usage()
        if argv[2] != "--blob" or argv[4] != "--proof":
            MerkleMembershipTool.mm_usage()
        strict = False
        if len(argv) == 7:
            if argv[6] != "--strict-chunk-padding":
                MerkleMembershipTool.mm_usage()
            strict = True
        return argv[3], argv[5], strict

    @staticmethod
    def mm_parse_batch(argv):
        if len(argv) not in (4, 5):
            MerkleMembershipTool.mm_usage()
        if argv[2] != "--input":
            MerkleMembershipTool.mm_usage()
        strict = False
        if len(argv) == 5:
            if argv[4] != "--strict-chunk-padding":
                MerkleMembershipTool.mm_usage()
            strict = True
        return argv[3], strict

    @staticmethod
    def mm_main():
        args = sys.argv
        if len(args) < 2:
            MerkleMembershipTool.mm_usage()
        if args[1] == "verify-segment":
            blob, proof, strict = MerkleMembershipTool.mm_parse_verify(args)
            MerkleMembershipTool.mm_process_single(blob, proof, strict)
        elif args[1] == "batch-range-verify":
            batch, strict = MerkleMembershipTool.mm_parse_batch(args)
            MerkleMembershipTool.mm_batch(batch, strict)
        else:
            MerkleMembershipTool.mm_usage()


if __name__ == "__main__":
    MerkleMembershipTool.mm_main()
EOF

chmod +x /app/merkle_membership_tool.py
echo "Solution written to /app/merkle_membership_tool.py"
