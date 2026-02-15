#!/usr/bin/env python3
"""
Mashup Program - Download, convert, cut and merge audio from YouTube videos
Author: Roll Number 1015579
Usage: python 1015579.py <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>
Example: python 1015579.py "Sharry Maan" 20 20 1015556-output.mp3
"""

import sys
import os
from pytubefix import YouTube, Search
from moviepy.editor import AudioFileClip, concatenate_audioclips
import re


def validate_inputs(args):
    """Validate command line arguments"""
    if len(args) != 5:
        print("Error: Incorrect number of parameters")
        print("Usage: python <program.py> <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>")
        print("Example: python 1015579.py \"Sharry Maan\" 20 20 1015556-output.mp3")
        sys.exit(1)
    
    singer_name = args[1]
    
    try:
        num_videos = int(args[2])
        if num_videos <= 10:
            print("Error: Number of videos must be greater than 10")
            sys.exit(1)
    except ValueError:
        print("Error: Number of videos must be a valid integer")
        sys.exit(1)
    
    try:
        audio_duration = int(args[3])
        if audio_duration <= 20:
            print("Error: Audio duration must be greater than 20 seconds")
            sys.exit(1)
    except ValueError:
        print("Error: Audio duration must be a valid integer")
        sys.exit(1)
    
    output_file = args[4]
    if not output_file.endswith('.mp3'):
        print("Warning: Output file should have .mp3 extension")
    
    return singer_name, num_videos, audio_duration, output_file


def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    return re.sub(r'[<>:"/\\|?*]', '', filename)


def download_videos(singer_name, num_videos):
    """Download videos from YouTube using pytubefix"""
    print(f"\nSearching for videos by '{singer_name}'...")
    
    try:
        # Search for videos
        search = Search(singer_name)
        videos = []
        
        for result in search.results:
            if len(videos) >= num_videos:
                break
            videos.append(result)
        
        if len(videos) < num_videos:
            print(f"Warning: Only found {len(videos)} videos, downloading available videos")
        
        downloaded_files = []
        temp_dir = "temp_downloads"
        os.makedirs(temp_dir, exist_ok=True)
        
        print(f"\nDownloading {len(videos)} videos...")
        for i, video in enumerate(videos, 1):
            try:
                print(f"Downloading video {i}/{len(videos)}: {video.title}")
                
                # Download audio stream
                audio_stream = video.streams.filter(only_audio=True).first()
                if audio_stream:
                    output_path = audio_stream.download(output_path=temp_dir, 
                                                       filename=f"video_{i}.mp4")
                    downloaded_files.append(output_path)
                else:
                    print(f"Warning: No audio stream found for video {i}")
                    
            except Exception as e:
                print(f"Error downloading video {i}: {str(e)}")
                continue
        
        return downloaded_files, temp_dir
    
    except Exception as e:
        print(f"Error during video search/download: {str(e)}")
        sys.exit(1)


def convert_and_cut_audio(video_files, duration):
    """Convert videos to audio and cut to specified duration"""
    print(f"\nConverting and cutting audio to {duration} seconds...")
    
    audio_clips = []
    
    for i, video_file in enumerate(video_files, 1):
        try:
            print(f"Processing file {i}/{len(video_files)}: {os.path.basename(video_file)}")
            
            # Load audio from video
            audio_clip = AudioFileClip(video_file)
            
            # Cut to specified duration
            if audio_clip.duration > duration:
                audio_clip = audio_clip.subclip(0, duration)
            else:
                print(f"Warning: Video {i} is shorter than {duration} seconds ({audio_clip.duration:.1f}s)")
            
            audio_clips.append(audio_clip)
            
        except Exception as e:
            print(f"Error processing file {i}: {str(e)}")
            continue
    
    return audio_clips


def merge_audio(audio_clips, output_file):
    """Merge all audio clips into a single file"""
    print(f"\nMerging {len(audio_clips)} audio clips...")
    
    try:
        # Concatenate all audio clips
        final_clip = concatenate_audioclips(audio_clips)
        
        # Write to output file
        final_clip.write_audiofile(output_file, codec='libmp3lame', bitrate='192k')
        
        # Close all clips
        final_clip.close()
        for clip in audio_clips:
            clip.close()
        
        print(f"\nSuccess! Mashup created: {output_file}")
        print(f"Total duration: {final_clip.duration:.1f} seconds")
        
    except Exception as e:
        print(f"Error merging audio: {str(e)}")
        sys.exit(1)


def cleanup(temp_dir, video_files):
    """Clean up temporary files"""
    print("\nCleaning up temporary files...")
    
    try:
        for file in video_files:
            if os.path.exists(file):
                os.remove(file)
        
        if os.path.exists(temp_dir) and not os.listdir(temp_dir):
            os.rmdir(temp_dir)
    
    except Exception as e:
        print(f"Warning: Error during cleanup: {str(e)}")


def main():
    """Main function"""
    try:
        # Validate inputs
        singer_name, num_videos, audio_duration, output_file = validate_inputs(sys.argv)
        
        print("="*60)
        print("MASHUP CREATOR")
        print("="*60)
        print(f"Singer: {singer_name}")
        print(f"Number of videos: {num_videos}")
        print(f"Audio duration per video: {audio_duration} seconds")
        print(f"Output file: {output_file}")
        print("="*60)
        
        # Download videos
        video_files, temp_dir = download_videos(singer_name, num_videos)
        
        if not video_files:
            print("Error: No videos were downloaded successfully")
            sys.exit(1)
        
        # Convert and cut audio
        audio_clips = convert_and_cut_audio(video_files, audio_duration)
        
        if not audio_clips:
            print("Error: No audio clips were created successfully")
            cleanup(temp_dir, video_files)
            sys.exit(1)
        
        # Merge audio
        merge_audio(audio_clips, output_file)
        
        # Cleanup
        cleanup(temp_dir, video_files)
        
        print("\nMashup creation completed successfully!")
        
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
