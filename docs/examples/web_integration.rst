Web Integration Examples
========================

This guide demonstrates how to integrate Avatarize with web applications.

Flask Integration
-----------------

Integrate with Flask web framework:

.. code-block:: python

   from flask import Flask, request, jsonify, send_file
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   import os
   import uuid

   app = Flask(__name__)
   creator = AvatarCreator()
   db = DatabaseAdapterFactory.create_adapter("avatars.db")

   @app.route('/api/avatars/create', methods=['POST'])
   def create_avatar():
       if 'image' not in request.files:
           return jsonify({'error': 'No image provided'}), 400
       
       image_file = request.files['image']
       sizes = request.form.get('sizes', '64,128,256').split(',')
       
       # Save uploaded file temporarily
       temp_filename = f"/tmp/{uuid.uuid4()}.jpg"
       image_file.save(temp_filename)
       
       try:
           # Create avatar variants
           variants, source_hash = creator.create_variants(
               temp_filename, 
               "./static/avatars",
               sizes=[int(size) for size in sizes]
           )
           
           # Store in database
           avatar_data = {
               'source_hash': source_hash,
               'variants': variants,
               'original_filename': image_file.filename
           }
           db.insert_avatar(avatar_data)
           
           # Return variant URLs
           variant_urls = [
               f"/static/avatars/{os.path.basename(variant['path'])}" 
               for variant in variants
           ]
           
           return jsonify({
               'success': True,
               'variants': variant_urls,
               'source_hash': source_hash
           })
           
       finally:
           # Clean up temp file
           if os.path.exists(temp_filename):
               os.remove(temp_filename)

   @app.route('/api/avatars/<avatar_hash>')
   def get_avatar(avatar_hash):
       avatar = db.get_avatar_by_hash(avatar_hash)
       if not avatar:
           return jsonify({'error': 'Avatar not found'}), 404
       
       return jsonify(avatar)

FastAPI Integration
-------------------

Integrate with FastAPI for async operations:

.. code-block:: python

   from fastapi import FastAPI, UploadFile, File, Form
   from fastapi.responses import JSONResponse
   from avatarize.core import AsyncAvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   import asyncio
   import uuid
   import os

   app = FastAPI()
   creator = AsyncAvatarCreator()
   db = DatabaseAdapterFactory.create_adapter("avatars.db")

   @app.post("/api/avatars/create")
   async def create_avatar(
       image: UploadFile = File(...),
       sizes: str = Form("64,128,256")
   ):
       # Save uploaded file
       temp_filename = f"/tmp/{uuid.uuid4()}.jpg"
       with open(temp_filename, "wb") as f:
           content = await image.read()
           f.write(content)
       
       try:
           # Create avatar variants asynchronously
           variants, source_hash = await creator.create_variants(
               temp_filename,
               "./static/avatars",
               sizes=[int(size) for size in sizes.split(',')]
           )
           
           # Store in database
           avatar_data = {
               'source_hash': source_hash,
               'variants': variants,
               'original_filename': image.filename
           }
           await db.insert_avatar_async(avatar_data)
           
           variant_urls = [
               f"/static/avatars/{os.path.basename(variant['path'])}" 
               for variant in variants
           ]
           
           return JSONResponse({
               'success': True,
               'variants': variant_urls,
               'source_hash': source_hash
           })
           
       finally:
           if os.path.exists(temp_filename):
               os.remove(temp_filename)

   @app.get("/api/avatars/{avatar_hash}")
   async def get_avatar(avatar_hash: str):
       avatar = await db.get_avatar_by_hash_async(avatar_hash)
       if not avatar:
           return JSONResponse({'error': 'Avatar not found'}, status_code=404)
       
       return avatar

Django Integration
------------------

Integrate with Django framework:

.. code-block:: python

   from django.http import JsonResponse
   from django.views import View
   from django.core.files.storage import FileSystemStorage
   from avatarize.core import AvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   import uuid
   import os

   class AvatarCreateView(View):
       def post(self, request):
           if 'image' not in request.FILES:
               return JsonResponse({'error': 'No image provided'}, status=400)
           
           image_file = request.FILES['image']
           sizes = request.POST.get('sizes', '64,128,256').split(',')
           
           # Save uploaded file
           fs = FileSystemStorage()
           filename = fs.save(f"temp/{uuid.uuid4()}.jpg", image_file)
           temp_path = fs.path(filename)
           
           try:
               creator = AvatarCreator()
               db = DatabaseAdapterFactory.create_adapter("avatars.db")
               
               # Create avatar variants
               variants, source_hash = creator.create_variants(
                   temp_path,
                   "./media/avatars",
                   sizes=[int(size) for size in sizes]
               )
               
               # Store in database
               avatar_data = {
                   'source_hash': source_hash,
                   'variants': variants,
                   'original_filename': image_file.name
               }
               db.insert_avatar(avatar_data)
               
               variant_urls = [
                   f"/media/avatars/{os.path.basename(variant['path'])}" 
                   for variant in variants
               ]
               
               return JsonResponse({
                   'success': True,
                   'variants': variant_urls,
                   'source_hash': source_hash
               })
               
           finally:
               # Clean up temp file
               if os.path.exists(temp_path):
                   os.remove(temp_path)

WebSocket Integration
---------------------

Real-time avatar creation with WebSockets:

.. code-block:: python

   import websockets
   import json
   import asyncio
   from avatarize.core import AsyncAvatarCreator
   from avatarize.database import DatabaseAdapterFactory
   import base64
   import uuid

   async def avatar_websocket_handler(websocket):
       creator = AsyncAvatarCreator()
       db = DatabaseAdapterFactory.create_adapter("avatars.db")
       
       async for message in websocket:
           try:
               data = json.loads(message)
               
               if data['type'] == 'create_avatar':
                   # Decode base64 image
                   image_data = base64.b64decode(data['image'])
                   temp_filename = f"/tmp/{uuid.uuid4()}.jpg"
                   
                   with open(temp_filename, 'wb') as f:
                       f.write(image_data)
                   
                   try:
                       # Create variants
                       variants, source_hash = await creator.create_variants(
                           temp_filename,
                           "./static/avatars",
                           sizes=data.get('sizes', [64, 128, 256])
                       )
                       
                       # Send progress updates
                       await websocket.send(json.dumps({
                           'type': 'progress',
                           'message': 'Variants created, storing in database...'
                       }))
                       
                       # Store in database
                       avatar_data = {
                           'source_hash': source_hash,
                           'variants': variants
                       }
                       await db.insert_avatar_async(avatar_data)
                       
                       # Send completion
                       await websocket.send(json.dumps({
                           'type': 'complete',
                           'variants': variants,
                           'source_hash': source_hash
                       }))
                       
                   finally:
                       if os.path.exists(temp_filename):
                           os.remove(temp_filename)
                           
           except Exception as e:
               await websocket.send(json.dumps({
                   'type': 'error',
                   'message': str(e)
               }))

   # Start WebSocket server
   start_server = websockets.serve(avatar_websocket_handler, "localhost", 8765)
   asyncio.get_event_loop().run_until_complete(start_server)
   asyncio.get_event_loop().run_forever()