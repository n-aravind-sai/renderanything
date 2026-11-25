import requests, json

data_str = '''{
  "bottle-race": {
    "video": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/mxi4z8qo40en?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=317b6c07f81908dc03637147258a7c650a3a22354409e6019e7aff2bbd982828&X-Amz-SignedHeaders=host&x-id=PutObject",
    "thumb": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/e5tog8uqyvcx?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=bb8ecd55148eb2e6ed0279ec9c4ff354011e8fd37a59e70a5794890e65144b67&X-Amz-SignedHeaders=host&x-id=PutObject",
    "caption": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/dh2jbprng8f1?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=620d1ee5622feed77ff92d6f504bc7faf75c1678494c35a9a82868a712573768&X-Amz-SignedHeaders=host&x-id=PutObject"
  },
  "how-a-car-engine-works": {
    "video": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/xpwr0wdgfhm8?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=1ee3fb476b2e530f93693d1e0d697bb4db32a05b0e1111f7c4468394004a429c&X-Amz-SignedHeaders=host&x-id=PutObject",
    "thumb": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/zinl8h7wjatz?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=339d283929b470fbe4cc4ec2efaef15d019e1d2fbe232ad930b13d31c55e9072&X-Amz-SignedHeaders=host&x-id=PutObject",
    "caption": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/kmox0by5gmpq?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173744Z&X-Amz-Expires=3600&X-Amz-Signature=eb9934c94a13403a205a0782048870c9d60d7252a67a355c26fe7f05cc4b1c9d&X-Amz-SignedHeaders=host&x-id=PutObject"
  },
  "inside-a-hair-clipper": {
    "video": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/nkaxzppljnz2?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173745Z&X-Amz-Expires=3600&X-Amz-Signature=2a66806857b184a9c841f159e06e084068696566c9054b01e00f7bfd2fdfd4ac&X-Amz-SignedHeaders=host&x-id=PutObject",
    "thumb": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/r8h68k61nmq0?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173745Z&X-Amz-Expires=3600&X-Amz-Signature=697a58457856582f69c4cec51a8536d1afa46118c11901618e91b0dc916435ae&X-Amz-SignedHeaders=host&x-id=PutObject"
  },
  "inside-a-wankel-engine": {
    "video": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/owlg0h2wq7fn?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173745Z&X-Amz-Expires=3600&X-Amz-Signature=1542d5b27bebf6ce8241e3319f4be7993888736c164c9fe4bcec9b2184577849&X-Amz-SignedHeaders=host&x-id=PutObject",
    "thumb": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/jskjmnh1lcug?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173745Z&X-Amz-Expires=3600&X-Amz-Signature=0725184910d2887d052cf22dc542a2c8ab6947b4889926c9db9971946b521ed8&X-Amz-SignedHeaders=host&x-id=PutObject"
  },
  "magnet-brake": {
    "video": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/qh13v314jcz3?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173745Z&X-Amz-Expires=3600&X-Amz-Signature=48b1cf6c9a6182060bab3ad4dc93321dec05e49d9536e742cd08472be785a9dd&X-Amz-SignedHeaders=host&x-id=PutObject",
    "thumb": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/7ar7kyelym97?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173746Z&X-Amz-Expires=3600&X-Amz-Signature=1d6fd5281133707e566a0733269d76b9ecf4722589f0115d32ae0624b3c58770&X-Amz-SignedHeaders=host&x-id=PutObject",
    "caption": "https://temp.4d4f16c61d89ec64e760039c4ec50717.r2.cloudflarestorage.com/session_scope/ok_xxdvEz5MTfzd/pr_vHbFzbUY_NkU/trs_7jCL95V6BW_8/files/ti4ifva4pfrg?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Content-Sha256=UNSIGNED-PAYLOAD&X-Amz-Credential=7685aa30fee07632b83ea58979a398d0%2F20261119%2Fus-east-1%2Fs3%2Faws4_request&X-Amz-Date=20261119T173746Z&X-Amz-Expires=3600&X-Amz-Signature=c3b88a1d8a4cf469bec99d3f281612e3f2602e82baed18c767e1f39e7a94ef1c&X-Amz-SignedHeaders=host&x-id=PutObject"
  }
}'''

urls = json.loads(data_str)
base_dir = r'C:\clipping\The motion lab'
thumb_dir = r'C:\clipping\The motion lab\thumbnails'
caption_dir = r'C:\clipping\The motion lab\captions'

for target, files in urls.items():
    print(f'Starting {target}...')
    v_path = f'{base_dir}\\{target}.mp4'
    with open(v_path, 'rb') as f:
        v_data = f.read()
    r = requests.put(files['video'], data=v_data, headers={'Content-Type': 'video/mp4'})
    print(f'  {target} video upload: {r.status_code}')

    t_path = f'{thumb_dir}\\{target}_thumb.jpg'
    with open(t_path, 'rb') as f:
        t_data = f.read()
    r = requests.put(files['thumb'], data=t_data, headers={'Content-Type': 'image/jpeg'})
    print(f'  {target} thumb upload: {r.status_code}')

    if 'caption' in files and files['caption']:
        c_path = f'{caption_dir}\\{target}.srt'
        with open(c_path, 'rb') as f:
            c_data = f.read()
        r = requests.put(files['caption'], data=c_data, headers={'Content-Type': 'text/plain'})
        print(f'  {target} caption upload: {r.status_code}')
print('All uploads finished!')
