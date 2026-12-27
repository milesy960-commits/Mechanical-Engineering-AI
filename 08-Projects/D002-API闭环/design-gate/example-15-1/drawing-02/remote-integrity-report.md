# D002 drawing delivery integrity report

Fresh clone used for the final check: `D:\AI-Projects\D002-remote-clone-03`.

## Commands and raw output

```text
git clone --no-checkout https://github.com/milesy960-commits/Mechanical-Engineering-AI.git D:\AI-Projects\D002-remote-clone-03
git -C D:\AI-Projects\D002-remote-clone-03 fetch origin drawing-02 --depth=2
From https://github.com/milesy960-commits/Mechanical-Engineering-AI
 * branch            drawing-02 -> FETCH_HEAD
git -C D:\AI-Projects\D002-remote-clone-03 rev-parse FETCH_HEAD
262b55a3733d1cd6ec5f8070a44c57c7091a7df8

git -C D:\AI-Projects\D002-remote-clone-03 cat-file -p FETCH_HEAD:<path> | git hash-object --stdin
git -C D:\AI-Projects\Mechanical-Engineering-AI-parts-01 cat-file -p 177571d:<path> | git hash-object --stdin
git hash-object --no-filters -- D:\AI-Projects\Mechanical-Engineering-AI-parts-01\<path>
```

## Three-way comparison

| File | Remote b1cce4f blob / SHA-256 / first 16 bytes | Local 177571d blob / SHA-256 / first 16 bytes | Existing local file blob / SHA-256 / first 16 bytes |
|---|---|---|---|
| `D002-15-1.pdf` | `01b9eddf0f80e940c0bbd15c9868d643c1535809` / `e6222e8fe3ee8f14361a91f2f83d44a1d28e9a91a2cf74b81410357558fbd070` / `59 aa e7 8a 78 2d ae e9 dc 6a d7 9d a2 eb 69 ba` | `8683cb76b97878d13de85d1ab739e76f4f30c5c2` / `9d3b4fbb672cdc18a144de43467e77aa95b29bea1232320142fa75d337c8ef02` / `25 50 44 46 2d 31 2e 34 0d 25 e2 e3 cf d3 0d 0a` | `8683cb76b97878d13de85d1ab739e76f4f30c5c2` / `9d3b4fbb672cdc18a144de43467e77aa95b29bea1232320142fa75d337c8ef02` / `25 50 44 46 2d 31 2e 34 0d 25 e2 e3 cf d3 0d 0a` |
| `D002-15-1-gb.dwg` | `c14f233a6cf0e28f80f303218d793735a3eb07fb` / `044b3bbffbf025cb32986e455138b05d0240b858c3a6c1b6dd1b80b4d4b20b06` / `59 aa e7 8a 78 2d ae e9 dc 6a d7 9d a2 eb 69 ba` | `a6dfea7539b562122044d0d692635684f53e3115` / `ccf8f9814bac1a2a0926d2d92a9ddcacab7cb161d5d8c6924febf00d4b436390` / `41 43 31 30 32 31 00 00 00 00 00 32 03 20 0d 00` | `a6dfea7539b562122044d0d692635684f53e3115` / `ccf8f9814bac1a2a0926d2d92a9ddcacab7cb161d5d8c6924febf00d4b436390` / `41 43 31 30 32 31 00 00 00 00 00 32 03 20 0d 00` |
| `D002-main-review.pdf` | `9febb0f96d3999a6f08a5d819bc3be2bdac38b31` / `b28140b39cb53a34840386504a1da9ec581dff0a820853edbe7555954a901cf4` / `59 aa e7 8a 78 2d ae e9 dc 6a d7 9d a2 eb 69 ba` | `1c531da3584284c1a1834a46610f65f460a092f4` / `97463d927f147e2d15394a2cc78a4f127e229fb54aaa2171442719f9b72f851e` / `25 50 44 46 2d 31 2e 34 0d 25 e2 e3 cf d3 0d 0a` | `1c531da3584284c1a1834a46610f65f460a092f4` / `97463d927f147e2d15394a2cc78a4f127e229fb54aaa2171442719f9b72f851e` / `25 50 44 46 2d 31 2e 34 0d 25 e2 e3 cf d3 0d 0a` |

## Conclusion

The three `b1cce4f` blobs are invalid and differ from both `177571d` and the existing local files. The corruption occurred during the previous remote upload. The local commit and local files are valid. The repaired ref `262b55a3733d1cd6ec5f8070a44c57c7091a7df8` was fetched from a fresh clone and contains the valid local blobs.
