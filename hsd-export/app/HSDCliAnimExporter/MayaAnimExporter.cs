using HSDRaw;
using HSDRaw.Common.Animation;
using HSDRaw.Tools;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace HSDCliAnimExporter
{
    /// <summary>
    /// Maya animation file exporter with proper value scaling
    /// </summary>
    public class MayaAnimExporter
    {
        public enum TrackType
        {
            translateX, translateY, translateZ,
            rotateX, rotateY, rotateZ, rotateW,
            scaleX, scaleY, scaleZ,
            visibility
        }

        public enum ControlType
        {
            translate, rotate, scale, visibility
        }

        public enum InfinityType
        {
            constant, linear, cycle, cycleRelative, oscillate
        }

        public enum InputType
        {
            time
        }

        public enum OutputType
        {
            linear, angular, time
        }

        /// <summary>
        /// A simplified key class for representing animation keyframes
        /// </summary>
        public class AnimKey
        {
            public float input, output;
            public string intan, outtan;
            public float t1 = 0, w1 = 1;
            public float t2 = 0, w2 = 1;

            public AnimKey()
            {
                intan = "linear";
                outtan = "linear";
            }
        }

        private class MayaTrack
        {
            public ControlType controlType;
            public TrackType type;
            public InputType input = InputType.time;
            public OutputType output = OutputType.linear;
            public InfinityType preInfinity = InfinityType.constant;
            public InfinityType postInfinity = InfinityType.constant;
            public bool weighted = false;
            public List<AnimKey> keys = new List<AnimKey>();

            public bool IsAngular()
            {
                return controlType == ControlType.rotate;
            }

            public bool IsTranslation()
            {
                return controlType == ControlType.translate;
            }
        }

        private class MayaNode
        {
            public string name;
            public List<MayaTrack> tracks = new List<MayaTrack>();
        }

        private class Header
        {
            public float animVersion = 1.1f;
            public string mayaVersion = "2015";
            public string timeUnit = "ntscf";
            public string linearUnit = "cm";
            public string angularUnit = "rad";
            public float startTime = 0;
            public float endTime = 0;
        }

        private Header header = new Header();
        private List<MayaNode> nodes = new List<MayaNode>();

        /// <summary>
        /// Exports a FigaTree animation to a Maya .anim file with proper value scaling
        /// </summary>
        public static void ExportAnimation(string filePath, byte[] animData, string animName)
        {
            // Parse the animation data
            HSDRawFile animFile = new HSDRawFile(animData);
            if (animFile.Roots.Count == 0 || animFile.Roots[0].Data == null)
                return;

            // Check if it's a FigaTree animation
            if (animFile.Roots[0].Data is HSD_FigaTree figaTree)
            {
                ExportFigaTree(filePath, figaTree, animName);
            }
        }

        /// <summary>
        /// Exports a FigaTree animation to a Maya .anim file with proper value scaling
        /// </summary>
        public static void ExportFigaTree(string filePath, HSD_FigaTree figaTree, string animName)
        {
            MayaAnimExporter exporter = new MayaAnimExporter();
            exporter.header.endTime = figaTree.FrameCount;

            // Process all nodes
            for (int nodeIndex = 0; nodeIndex < figaTree.Nodes.Count; nodeIndex++)
            {
                var node = figaTree.Nodes[nodeIndex];

                MayaNode mayaNode = new MayaNode()
                {
                    name = $"JOBJ_{nodeIndex}"
                };
                exporter.nodes.Add(mayaNode);
                // Process all tracks
                foreach (var track in node.Tracks)
                {
                    // Create maya track
                    MayaTrack mayaTrack = new MayaTrack();

                    // Set track type based on JointTrackType
                    switch (track.JointTrackType)
                    {
                        case JointTrackType.HSD_A_J_ROTX:
                            mayaTrack.type = TrackType.rotateX;
                            mayaTrack.controlType = ControlType.rotate;
                            mayaTrack.output = OutputType.angular;
                            break;
                        case JointTrackType.HSD_A_J_ROTY:
                            mayaTrack.type = TrackType.rotateY;
                            mayaTrack.controlType = ControlType.rotate;
                            mayaTrack.output = OutputType.angular;
                            break;
                        case JointTrackType.HSD_A_J_ROTZ:
                            mayaTrack.type = TrackType.rotateZ;
                            mayaTrack.controlType = ControlType.rotate;
                            mayaTrack.output = OutputType.angular;
                            break;
                        case JointTrackType.HSD_A_J_SCAX:
                            mayaTrack.type = TrackType.scaleX;
                            mayaTrack.controlType = ControlType.scale;
                            break;
                        case JointTrackType.HSD_A_J_SCAY:
                            mayaTrack.type = TrackType.scaleY;
                            mayaTrack.controlType = ControlType.scale;
                            break;
                        case JointTrackType.HSD_A_J_SCAZ:
                            mayaTrack.type = TrackType.scaleZ;
                            mayaTrack.controlType = ControlType.scale;
                            break;
                        case JointTrackType.HSD_A_J_TRAX:
                            mayaTrack.type = TrackType.translateX;
                            mayaTrack.controlType = ControlType.translate;
                            break;
                        case JointTrackType.HSD_A_J_TRAY:
                            mayaTrack.type = TrackType.translateY;
                            mayaTrack.controlType = ControlType.translate;
                            break;
                        case JointTrackType.HSD_A_J_TRAZ:
                            mayaTrack.type = TrackType.translateZ;
                            mayaTrack.controlType = ControlType.translate;
                            break;
                        default:
                            continue; // Skip unsupported track types
                    }
                    

                    mayaNode.tracks.Add(mayaTrack);

                    // Process the track's buffer data to extract keyframes
                    if (track.Buffer == null || track.Buffer.Length == 0)
                        continue;

                    // Create FOBJ for decoding
                    var fobj = new HSD_FOBJ();
                    fobj.Buffer = track.Buffer;
                    fobj.JointTrackType = track.JointTrackType;
                    fobj.ValueFormat = track.ValueFormat;
                    fobj.ValueScale = track.ValueScale;
                    fobj.TanFormat = track.TanFormat;
                    fobj.TanScale = track.TanScale;

                    // Create FOBJ_Player for proper tangent calculation
                    var fobjPlayer = new FOBJ_Player(fobj);

                    FOBJAnimState prevState = null;
                    if (mayaTrack.IsAngular())
                        mayaTrack.output = OutputType.angular;

                    // Process each key in the track using FOBJ_Player approach
                    for (int i = 0; i < fobjPlayer.Keys.Count; i++)
                    {
                        var key = fobjPlayer.Keys[i];

                        // Skip slope keys as they don't generate actual keyframes
                        if (key.InterpolationType == GXInterpolationType.HSD_A_OP_SLP)
                            continue;

                        // Get current state at this key frame
                        FOBJAnimState state = fobjPlayer.GetState(key.Frame);
                        bool nextSlope = i + 1 < fobjPlayer.Keys.Count && fobjPlayer.Keys[i + 1].InterpolationType == GXInterpolationType.HSD_A_OP_SLP;

                        // Assuming last frame - if last frame shift frame information over
                        if (key.Frame == state.t1)
                        {
                            state.t0 = state.t1;
                            state.p0 = state.p1;
                            state.d0 = state.d1;
                        }

                        AnimKey animKey = new AnimKey();
                        animKey.input = state.t0;
                        animKey.output = state.p0;
                        // set step type for constant and key
                        if (state.op_intrp == GXInterpolationType.HSD_A_OP_CON ||
                            state.op_intrp == GXInterpolationType.HSD_A_OP_KEY)
                        {
                            animKey.intan = "auto";
                            animKey.outtan = "step";
                        }

                        // set tangents for weighted slopes
                        if (state.op_intrp == GXInterpolationType.HSD_A_OP_SLP
                            || state.op_intrp == GXInterpolationType.HSD_A_OP_SPL0
                                || state.op_intrp == GXInterpolationType.HSD_A_OP_SPL)
                        {
                            animKey.t1 = state.d0;
                            animKey.t2 = state.d0;
                            if (nextSlope && prevState != null)
                                animKey.t1 = prevState.d1;
                            animKey.intan = "spline";
                            animKey.outtan = "spline";
                        }

                        prevState = state;

                        // Convert tangents from tan to degrees
                        animKey.t1 = (float)Math.Atan(animKey.t1) * 180.0f / (float)Math.PI;
                        animKey.t2 = (float)Math.Atan(animKey.t2) * 180.0f / (float)Math.PI;

                        if (mayaTrack.IsAngular())
                        {
                            // Convert angles from radians to degrees
                            // These conversions are commented out because HSD already uses radians
                            // animKey.output = animKey.output * 180.0f / (float)Math.PI;
                            // animKey.t1 = animKey.t1 * 180.0f / (float)Math.PI;
                            // animKey.t2 = animKey.t2 * 180.0f / (float)Math.PI;
                        }

                        // add final key
                        mayaTrack.keys.Add(animKey);
                        // --- END MODIFICATION FOR DUPLICATE KEYFRAMES ---
                    }
                }
            }

            // Save the animation to file
            exporter.Save(filePath);
        }

        /// <summary>
        /// Saves the Maya animation to a file
        /// </summary>
        private void Save(string filePath)
        {
            using (StreamWriter file = new StreamWriter(filePath))
            {
                file.WriteLine("animVersion " + header.animVersion + ";");
                file.WriteLine("mayaVersion " + header.mayaVersion + ";");
                file.WriteLine("timeUnit " + header.timeUnit + ";");
                file.WriteLine("linearUnit " + header.linearUnit + ";");
                file.WriteLine("angularUnit " + header.angularUnit + ";");
                file.WriteLine("startTime " + header.startTime + ";");
                file.WriteLine("endTime " + header.endTime + ";");

                foreach (MayaNode node in nodes)
                {
                    int trackIndex = 0;
                    if (node.tracks.Count == 0)
                    {
                        // Add a special dummy line for nodes with no animation
                        file.WriteLine($"anim {node.name} 0 1 {trackIndex++};");
                        continue;
                    }

                    foreach (MayaTrack track in node.tracks)
                    {
                        // Format the anim line based on the control type
                        file.WriteLine($"anim {track.controlType}.{track.type} {track.type} {node.name} 0 1 {trackIndex++};");
                        file.WriteLine("animData {");
                        file.WriteLine($" input {track.input};");
                        file.WriteLine($" output {track.output};");
                        file.WriteLine($" weighted {(track.weighted ? 1 : 0)};");
                        file.WriteLine($" preInfinity {track.preInfinity};");
                        file.WriteLine($" postInfinity {track.postInfinity};");
                        file.WriteLine(" keys {");

                        foreach (AnimKey key in track.keys)
                        {
                             string tanin = key.intan == "spline" || key.intan == "fixed" || key.intan == "auto" ? " " + key.t1 + " " + key.w1 : "";
                            string tanout = key.intan == "spline" || key.outtan == "fixed" || key.outtan == "auto" ? " " + key.t2 + " " + key.w2 : "";
                            file.WriteLine($" {key.input} {key.output:N6} {key.intan} {key.outtan} 1 1 0{tanin}{tanout};");
                        }

                        file.WriteLine(" }");
                        file.WriteLine("}");
                    }
                }
            }
        }
    }
}

