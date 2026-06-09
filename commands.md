icacls "C:\Users\imadb\OneDrive\Bureau\AlgBlogs\algblogs.pem" /inheritance:r /grant:r "%USERNAME%:R"
ssh -i C:\Users\imadb\OneDrive\Bureau\AlgBlogs\algblogs.pem ec2-user@18.199.32.158

connect to the EC2 instance:
ssh -i ~/.ssh/algblogs.pem ec2-user@3.70.93.229
---

 cat > ~/.ssh/algblogcat > ~/.ssh/algblogs.pem << 'EOF'
-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEAwkj1fdJwb7ymNHGcM4isH9iT7tqoXYme0Y7DCRvmkkJmrsqu
gy9zWZupwsLIt+m/qOvaCDM5INC+Dq9udaDJS6C1/1a9/l6UtanbkguP1o2kjk5R
AIajw6SDLw3BjA7ye1vTeNwlcWkQbpX9fXZkE61NImgIGIru0mc988zTLekMNeJP
lGQ7lDAnSaoiX4WefCdi7d2p2b1m6VFOd9EOm2upPa0g9WaHVXopNarpSC25wPZk
D9jsE0ozk0c4iaxwzXxcVUEN/0vgclM42kQp0hGzOObqLqX9ajK4Zc4SiB7HSIiE
86eQGTSVN3/Phto2xhWT7r1igS2/bja1/GNxhQIDAQABAoIBAFkeem2C0EyQ7nR0
AMCq2rmo8QLJjh2J+S4LHG/bOoKwrsVS94X5iCH8g3xxOP0T3fSwa00DohrpZaT6
1+JhJLTqPVGpCnHaFMDX734oi4xRYMBeME3bdNdTaVF2L+f9G0F2t6Ri51IEbaMs
biDU48ca4Zz8t2n6oN4muYZR2DTgOwu0K7SF7sIFgmTAEfWWHDSA3USa2saDC9NJ
sPu9PD0s+lGRgf15YKelix0uf+/hYUR1/rX7mb2rV9xj9DsmLnob2U81imv5ERLZ
XhFmutGZ0h7RXLV/ir5BLW4cig6gA3pDDCvxQYsns1asrthwn83lAIZqEYAQUzCn
0FamcSkCgYEA6P0Wn3pPJ8GqxjmYAU5m/XcgwozY56kE8OVD3E+qAODnB8fmw0a7
pJwNUSRnzqK7MnAv+LQVlYCAnRmfy8TGtvkEEBMg7dXT+OkikXbqGmpPUiLB4DdM
eIv43Lz/60oG8hWbZvzl6cUrYuH0Rjbot2MWEndpJQTmrDd/YQq+jT8CgYEA1XlI
kVHy2a1j3+2PpSG95FtZaxvrvp59aPeFf5l6Y4eVaTet+wtxfQ4EzzAXpbR5ljyH
68JF1eyEW99ISCRfTLlRqI9SZ9oA/7RK/mUzkTMGQIRTXlmNDd71g3FEE+bkMUkl
2F1o9Ecdj+KDrANKCsjsrrCMu/of6LY9PeV6HDsCgYEA4xHGeqc5fgXB6m83Ng6z
UVRJGVMsEpsntZ+8A3ugtDp875hjzu2g800jrXFNupXe28l692iLoKkcr//JPU8K
XElVLFV4QlOjw3NzvVGn1xbFN8eoLF24qcPBR2DsCuSa4FUun7DaYntHTZfp+oSJ
SjHH0TePwgSEzFNKUcmm7QECgYEAzbYsWe1wapeN8RIKJIUZal8lEfQ7/trX2zj7
KnUJ3bOgJV6Eh7EFUg8aT1X207XQnRgDmwsBJR7ghW/rRanXNCY5LIfAT1djMwXY
ZsG7KabT1YQumnMNXFqImHujsNIFAAGPOKr7IrsNH8SWQkKBLVdlzQlQ9SwZZ7WF
2omyXFUCgYB7gWCrWrkzru4IIhcgw83u7Q1gx5XuF1VbCNqmL/YG22NIYbXG91D7
TnsOZd9RZBJCgPRAamZV+9nlmvdmmUMAwiWeXnL+58V5SwcNphsG6ztyCRy3BJkK
GPNTMWrIsUMV6qxiPi9tpf04i1VnOz9JEkBx+Ej6sT0C+9mpXihUuQ==
-----END RSA PRIVATE KEY-----
EOF
chmod 600 ~/.ssh/algblogs.pem
ssh -i ~/.ssh/algblogs.pem ec2-user@18.199.32.158
   ,     #_
   ~\_  ####_
  ~~  \_#####\
  ~~     \###|
  ~~       \#/ ___   Amazon Linux 2023 (ECS Optimized)
   ~~       V~' '->
    ~~~         /
      ~~._.   _/
         _/ _/
       _/m/'

For documentation, visit http://aws.amazon.com/documentation/ecs
Last login: Thu Jun  4 13:17:02 2026 from 35.159.53.93
[ec2-user@ip-172-31-10-15 ~]$ 
---