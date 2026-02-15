#!/usr/bin/env python3
"""
Mashup Web Service - Flask application for creating audio mashups (No Email Version)
Author: Roll Number 1015579
"""

from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import os
import zipfile
import re
from pytubefix import YouTube, Search
from moviepy.editor import AudioFileClip, concatenate_audioclips
import secrets
from datetime import datetime

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Directories
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    return re.sub(r'[<>:"/\\|?*]', '', filename)


def download_videos(singer_name, num_videos, temp_dir):
    """Download videos from YouTube"""
    try:
        search = Search(singer_name)
        videos = []
        
        for result in search.results:
            if len(videos) >= num_videos:
                break
            videos.append(result)
        
        downloaded_files = []
        
        for i, video in enumerate(videos, 1):
            try:
                audio_stream = video.streams.filter(only_audio=True).first()
                if audio_stream:
                    output_path = audio_stream.download(output_path=temp_dir, 
                                                       filename=f"video_{i}.mp4")
                    downloaded_files.append(output_path)
            except Exception as e:
                print(f"Error downloading video {i}: {str(e)}")
                continue
        
        return downloaded_files
    
    except Exception as e:
        raise Exception(f"Error during video download: {str(e)}")


def convert_and_cut_audio(video_files, duration):
    """Convert videos to audio and cut to specified duration"""
    audio_clips = []
    
    for video_file in video_files:
        try:
            audio_clip = AudioFileClip(video_file)
            
            if audio_clip.duration > duration:
                audio_clip = audio_clip.subclip(0, duration)
            
            audio_clips.append(audio_clip)
            
        except Exception as e:
            print(f"Error processing file: {str(e)}")
            continue
    
    return audio_clips


def merge_audio(audio_clips, output_file):
    """Merge all audio clips into a single file"""
    try:
        final_clip = concatenate_audioclips(audio_clips)
        final_clip.write_audiofile(output_file, codec='libmp3lame', bitrate='192k')
        
        final_clip.close()
        for clip in audio_clips:
            clip.close()
        
        return True
    
    except Exception as e:
        raise Exception(f"Error merging audio: {str(e)}")


def create_mashup(singer_name, num_videos, duration):
    """Create mashup and return output file path"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    temp_dir = os.path.join(UPLOAD_FOLDER, f"temp_{timestamp}")
    os.makedirs(temp_dir, exist_ok=True)
    
    try:
        # Download videos
        video_files = download_videos(singer_name, num_videos, temp_dir)
        
        if not video_files:
            raise Exception("No videos were downloaded successfully")
        
        # Convert and cut audio
        audio_clips = convert_and_cut_audio(video_files, duration)
        
        if not audio_clips:
            raise Exception("No audio clips were created successfully")
        
        # Merge audio
        output_file = os.path.join(OUTPUT_FOLDER, f"mashup_{timestamp}.mp3")
        merge_audio(audio_clips, output_file)
        
        # Cleanup
        for file in video_files:
            if os.path.exists(file):
                os.remove(file)
        
        if os.path.exists(temp_dir):
            os.rmdir(temp_dir)
        
        return output_file
    
    except Exception as e:
        # Cleanup on error
        if os.path.exists(temp_dir):
            for file in os.listdir(temp_dir):
                os.remove(os.path.join(temp_dir, file))
            os.rmdir(temp_dir)
        raise e


def create_zip(file_path):
    """Create a zip file containing the mashup"""
    zip_path = file_path.replace('.mp3', '.zip')
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(file_path, os.path.basename(file_path))
    
    return zip_path


@app.route('/')
def index():
    """Render the main form"""
    return render_template('index.html')


@app.route('/create_mashup', methods=['POST'])
def create_mashup_route():
    """Handle mashup creation request"""
    try:
        # Get form data
        singer_name = request.form.get('singer_name', '').strip()
        num_videos = request.form.get('num_videos', '')
        duration = request.form.get('duration', '')
        
        # Validate inputs
        if not singer_name:
            flash('Please provide a singer name', 'error')
            return redirect(url_for('index'))
        
        try:
            num_videos = int(num_videos)
            if num_videos <= 0:
                flash('Number of videos must be a positive number', 'error')
                return redirect(url_for('index'))
        except ValueError:
            flash('Number of videos must be a valid integer', 'error')
            return redirect(url_for('index'))
        
        try:
            duration = int(duration)
            if duration <= 0:
                flash('Duration must be a positive number', 'error')
                return redirect(url_for('index'))
        except ValueError:
            flash('Duration must be a valid integer', 'error')
            return redirect(url_for('index'))
        
        # Create mashup
        flash('Creating mashup... This may take a few minutes.', 'info')
        output_file = create_mashup(singer_name, num_videos, duration)
        
        # Create zip file
        zip_file = create_zip(output_file)
        
        # Send file for download
        return send_file(
            zip_file,
            as_attachment=True,
            download_name=f'mashup_{singer_name.replace(" ", "_")}.zip',
            mimetype='application/zip'
        )
    
    except Exception as e:
        flash(f'Error: {str(e)}', 'error')
        return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
